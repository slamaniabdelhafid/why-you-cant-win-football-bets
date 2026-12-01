# Models: mathematics and definitions

Notation: match i, home team h, away team a, league g; x, y = home and away goals; outcome
r ∈ {H, D, A}; decimal odds o; implied π = 1/o; booksum B = Σπ. Code references are given per section.
Every gradient used in code is checked numerically in `tests/test_models.py`.

---

## 1. Margin removal (`edgelab/odds/margin.py`)

Bookmaker prices satisfy B > 1 (the overround). We want probabilities p with Σp = 1.

| Method | Formula | Free parameter solved so that Σp = 1 |
|---|---|---|
| Proportional | p_i = π_i / B | none |
| Additive | p_i = π_i − (B − 1)/K | none (can go negative, then the row is dropped) |
| Power | p_i = π_i^c | c (> 1 when B > 1). The margin is taken more from longshots |
| Shin | p_i = [√(z² + 4(1 − z) π_i²/B) − z] / (2(1 − z)) | z ∈ [0, 1), the "insider share" |
| Odds ratio | p_i = π_i / (c + π_i − cπ_i), i.e. [π/(1−π)] / [p/(1−p)] = c | c ≥ 1 |

**Shin's model.** A bookmaker facing a fraction z of insiders, who know the winner, sets prices
so their expected loss to insiders is covered. Solving the equilibrium gives
π_i = √(z p_i + (1−z) p_i² ...) up to the booksum normalisation. Inverting gives the expression above.
For z → 0 it reduces to proportional. Because the insider term is ∝ p_i but the noise-trader term
is ∝ p_i², the correction is relatively larger for longshots, which is how it reproduces the favourite–longshot bias.

**Root finding.** For power, Shin and odds-ratio, Σp is monotone in the parameter, so vectorised
bisection (100 iterations, ~1e-15 tolerance) is exact and robust. Tests check Σp = 1, that fair odds are
returned unchanged, and that the FLB-aware methods move probability from longshots to favourites.

**Choice (C1, `research/phase3/c1_margin_removal.py`):** power, for both 1X2 and O/U 2.5.

## 2. Rating models

### 2.1 Elo (`edgelab/features/elo.py`)
Ratings R (pool-wide: England's E0 and E1 share one pool). Expected home score
E = 1 / (1 + 10^{−(R_h + HFA − R_a)/400}); actual S ∈ {1, ½, 0}.
Update with goal-difference multiplier (Hvattum & Arntzen 2010):

  Δ = K · (1 + |x − y|)^λ · (S − E),  R_h ← R_h + Δ,  R_a ← R_a − Δ.

Season handling uses pre-season information only. A team's first match in a new season regresses its rating toward
the mean end-of-season rating of its previous league: R ← R̄ + (1 − ρ_s)(R − R̄). A team new to the pool
starts at the mean of last season's three lowest ratings in that league (a proxy for the relegated teams).
All matches on a date read pre-match ratings before any update on that date (no same-day leakage).

Tuned on 2008/09–2011/12 (`c2_ratings.py`): K = 10, HFA = 20, λ = 0.75, ρ_s = 0.

### 2.2 Pi-ratings (`edgelab/features/pi.py`), Constantinou & Fenton (2013)
Each team has home and away ratings (R^H, R^A) on a goal-difference scale.
g(R) = sign(R)(b^{|R|/c} − 1); predicted GD ĝ = g(R_h^H) − g(R_a^A); error e = (x − y) − ĝ;
ψ(e) = sign(e)·c·log_b(1 + |e|).
Updates: R_h^H += λψ, R_h^A += γλψ, R_a^A −= λψ, R_a^H −= γλψ (b = 10, c = 3).
Tuned: λ = 0.035, γ = 0.9, season regression 0.1.

### 2.3 Ordered logit mapping (`edgelab/models/ordered_logit.py`)
Latent home strength η = β·x (x = Elo difference and/or pi ĝ, standardised). With league-specific cutpoints θ1,g < θ2,g:

  P(A) = σ(θ1,g − η),  P(A ∪ D) = σ(θ2,g − η),  P(H) = 1 − σ(θ2,g − η),

with θ2 = θ1 + exp(δ) to keep the cutpoints ordered. Fitted by maximum likelihood (L-BFGS, tiny ridge).
In walk-forward use it's refit each season on all earlier seasons (2008/09 … S−1).

## 3. Dixon–Coles (`edgelab/models/dixon_coles.py`)

log λ_i = μ_g + η_g + α_h + δ_a,  log ν_i = μ_g + α_a + δ_h
(α = attack, δ = defensive weakness, η_g = home advantage of league g, μ_g = league scoring level).

P(x, y) = τ(x, y) · Pois(x; λ) · Pois(y; ν), with τ(0,0) = 1 − λνρ, τ(0,1) = 1 + λρ,
τ(1,0) = 1 + νρ, τ(1,1) = 1 − ρ, otherwise 1. The τ factor adjusts the four low scores whose frequencies the
independent Poisson gets wrong. ρ < 0 increases 0-0 and 1-1 and decreases 1-0 and 0-1.

**Weighted penalised log-likelihood** at fit time t (matches before t, within a 4-year window):

  ℓ(θ) = Σ_i w_i [log τ_i + x_i log λ_i − λ_i + y_i log ν_i − ν_i] − κ Σ_teams (α² + δ²),  w_i = exp(−ξ(t − t_i)).

The ridge κ identifies the team effects (instead of a sum-to-zero constraint) and shrinks teams with little data.

**Gradient** (per match, ∂ℓ_i/∂log λ = w(x − λ + A), ∂ℓ_i/∂log ν = w(y − ν + B), ∂ℓ_i/∂ρ = wC):
- (0,0): A = B = −λνρ/τ, C = −λν/τ
- (0,1): A = λρ/τ, C = λ/τ
- (1,0): B = νρ/τ, C = ν/τ
- (1,1): C = −1/τ

These are chained to α, δ, μ, η by summing over matches (np.bincount). L-BFGS-B uses this
gradient with ρ ∈ [−0.25, 0.25], warm-started from the previous fit.

**Probabilities.** Score matrix for x, y ≤ 10 with τ applied and renormalised. P(H) = Σ_{x>y},
P(D) = Σ_{x=y}, P(A) = Σ_{x<y}, P(Over 2.5) = Σ_{x+y≥3}.

**Teams absent from the window** (newly promoted) get α = mean of the 3 lowest α and δ = mean of the 3 highest δ.

**Refit schedule:** twice per ISO week (Mon–Thu, Fri–Sun). Each segment's matches are predicted from
a fit on data strictly before the segment's first date. Tuned on 2008/09–2011/12 by 1X2 + O/U log loss:
**ξ = 0.0019/day** (half-life ≈ 1 year, the same as Dixon & Coles' value) and **κ = 3**. O/U alone would have preferred
κ = 10 (tuning trade-off noted in `research/phase3/results/c2_dc_tuning.csv`). Evaluation fits: 4,252, all
converged; ρ mean −0.047 (range −0.195…0.125); home effect mean 0.25 log-goals (≈ ×1.28 home scoring).

## 4. ML models (`research/phase3/c2_ml.py`)
Inputs are as-of-kickoff features only (tuned Elo, pi-ratings, rolling 5/10-match goals, points, shots and
shots-on-target for and against, venue form, rest days, season progress, league scoring rate, league dummies).
No odds are used as inputs.
- **Multinomial logistic regression**: median imputation + missing indicators, standardisation, L2 penalty C.
- **LightGBM**: multiclass (1X2) or binary (O/U) log-loss objective, shallow trees (num_leaves ∈ {4, 8, 16}),
  learning rate 0.03, row/column subsampling, min_child_samples = 100. The number of trees comes from early stopping.
Hyperparameters are selected on train 2007/08–2010/11 / validate 2011/12, then fixed. Walk-forward: train on all seasons before S.
Selected: LR C = 0.001 (1X2 and O/U); LightGBM 8 leaves, 152 trees (1X2) / 113 trees (O/U). LightGBM gain importance
(last fold, 1X2): Elo difference 46%, pi ĝ 32%. Each remaining feature is ≤ 1.3%.

## 5. Blend / information test (`edgelab/models/blend.py`)
Logarithmic pooling, i.e. a conditional logit with outcome features z_k = [e_k, log m_k, log q_k]:

  p_k = exp(c_k + a log m_k + b log q_k) / Σ_j exp(c_j + a log m_j + b log q_j),  c_H = 0.

m = market (devigged closing), q = model. With b = 0 this is a recalibration of the market. **The model
adds information beyond the market iff b > 0 and the blend beats the recalibrated market out of
sample.** Newton–Raphson with analytic score s_i = z_{i,y} − Σ_k p_ik z_ik and Hessian −Σ_i Cov_p(z_i).
Cluster-robust covariance V = H⁻¹(Σ_g s_g s_gᵀ)H⁻¹ (g = matchweek) gives the z-test on b.

## 6. Scoring rules and tests (`edgelab/evaluation/`)
- Log loss −log p_y (primary decision metric, as Wheatcroft 2021 recommends), Brier Σ_k(p_k − o_k)²,
  RPS = (1/(K−1)) Σ_{k<K} (P_k − O_k)² on cumulative probabilities (ordered H > D > A in code order H, D, A).
- Calibration: reliability tables (one-vs-rest, 10 bins), ECE, and the logistic recalibration
  logit(o) = a + b·logit(p) (a = 0, b = 1 is perfect; b > 1 means under-confident).
- Paired tests: d_i = loss_model − loss_market. Mean with matchweek-cluster bootstrap 95% CI (resampling
  whole weeks), and a Diebold–Mariano-type t = d̄ / SE_cluster with t(G − 1) reference.

## 7. CLV and power (`research/phase3/c4_clv.py`, `c5_power.py`)
- Fair CLV of a bet at pre-closing price o_pre: o_pre · p_close − 1, where p_close is the power-devigged Pinnacle
  closing probability. That's the bet's expected return if the closing line is the truth.
- Flat-stake per-bet return R = o·1{win} − 1, Var(R) = o²p(1 − p). To detect mean edge e with a two-sided
  level α and power 1 − β: n = ((z_{1−α/2} + z_{1−β}) σ / e)², with σ estimated from the actual bet set
  and multiplied by the matchweek design effect where relevant.
