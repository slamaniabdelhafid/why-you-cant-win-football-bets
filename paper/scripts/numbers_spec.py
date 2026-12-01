"""Single source of every number quoted in the paper text.

Each entry: (macro name, source key, python expression over `d`, format). make_numbers.py evaluates these and writes
paper/generated/numbers.tex (one \\newcommand per number) and numbers.json (value + spec). check_numbers.py
re-evaluates every spec independently from the source files and compares.
"""
from pcommon import DATA, HO, P3, P4

SOURCES = {
    "ho": HO / "results.json",
    "mc2": HO / "test2_monte_carlo.csv", "mc3": HO / "test3_monte_carlo.csv",
    "path2": HO / "test2_paths.csv", "path3": HO / "test3_paths.csv",
    "c1": P3 / "c1_margin_methods.csv", "c3": P3 / "c3_1X2_top5_models.csv", "c3ou": P3 / "c3_OU25_top5_models.csv",
    "c3b": P3 / "c3_1X2_top5_blend.csv", "c4": P3 / "c4_clv.csv",
    "fb": P4 / "frozen_blend.json", "gspa": P4 / "s3_global_spa.csv", "s2spa": P4 / "s2_spa.csv",
    "s2v": P4 / "s2_consensus_variants.csv", "s2b": P4 / "s2b_clv_robustness.csv", "outl": P4 / "s2_max_outlier_diagnostics.csv",
    "bt": P4 / "s3_backtest_summary.csv", "btp": P4 / "s3_backtest_holdout_power.csv", "btmc": P4 / "s3_backtest_monte_carlo.csv",
    "allv": P4 / "s3_all_variants.csv",
    "cov": DATA / "coverage_league_season.csv", "hox": DATA / "holdout_exploratory.csv", "th": DATA / "theory.json",
    "pw": DATA / "power.json", "plc": DATA / "dev_placebo.csv", "need": DATA / "bets_needed.csv",
    "noise": DATA / "roi_noise_table.csv", "dll": DATA / "dev_dll_by_group.csv", "dbook": DATA / "dev_csoft_by_book.csv",
}

# shorthands used inside expressions
T1 = "d['results']['test1']"
T2 = "d['results']['test2']"
T3 = "d['results']['test3']"


def hx(test, by, key, col):
    return f"d[(d.test=='{test}')&(d.by=='{by}')&(d.key=='{key}')].{col}.iloc[0]"


def mc(rule, mode, col):
    return f"d[(d.rule=='{rule}')&(d['mode']=='{mode}')].{col}.iloc[0]"


def path(rule, col):
    return f"d[d.rule=='{rule}'].{col}.iloc[0]"


def s2(strategy, col):
    return f"d[d.strategy=='{strategy}'].{col}.iloc[0]"


def bt(strategy, col):
    return f"d[d.strategy=='{strategy}'].{col}.iloc[0]"


def c3(model, col):
    return f"d[d.model=='{model}'].{col}.iloc[0]"


def c1(set_, method, col, leagues="top5"):
    return f"d[(d.set=='{set_}')&(d.leagues=='{leagues}')&(d.method=='{method}')].{col}.iloc[0]"


S = []  # (name, source, expr, fmt)


def add(name, src, expr, fmt):
    S.append((name, src, expr, fmt))


# ------------------------------------------------------------------ data
add("NLeagues", "cov", "d.league.nunique()", "int")
add("NLeagueSeasons", "cov", "len(d)", "int")
add("NMatchesAll", "cov", "d.matches.sum()", "int")
add("NMatchesHoldoutAll", "cov", "d[d.season.isin(['2425','2526'])].matches.sum()", "int")
add("PinCovTopFiveHoTwo", "cov",
    "d[(d.season=='2526')&d.league.isin(['E0','SP1','I1','D1','F1'])].pinnacle_close.sum()/d[(d.season=='2526')&d.league.isin(['E0','SP1','I1','D1','F1'])].matches.sum()", "pct0")
add("PinCovTopFiveHoOne", "cov",
    "d[(d.season=='2425')&d.league.isin(['E0','SP1','I1','D1','F1'])].pinnacle_close.sum()/d[(d.season=='2425')&d.league.isin(['E0','SP1','I1','D1','F1'])].matches.sum()", "pct0")
add("NDevMatches", "c1", c1("pinnacle_close_1x2", "power", "n"), "int")
add("NDevMatchesOU", "c1", c1("pinnacle_close_ou", "power", "n"), "int")

# ------------------------------------------------------------------ margin removal (C1)
add("CalSlopeProp", "c1", c1("pinnacle_close_1x2", "proportional", "cal_slope"), "f3")
add("CalSlopePower", "c1", c1("pinnacle_close_1x2", "power", "cal_slope"), "f3")
add("CalSlopeShin", "c1", c1("pinnacle_close_1x2", "shin", "cal_slope"), "f3")
add("DLLPowerVsProp", "c1", c1("pinnacle_close_1x2", "power", "dLL_vs_prop"), "f5s")
add("DLLPowerVsPropP", "c1", c1("pinnacle_close_1x2", "power", "dLL_p"), "p")
add("LogLossMarketPin", "c1", c1("pinnacle_close_1x2", "power", "log_loss"), "f4")
add("LogLossMarketAvgCloseTopFive", "c1", c1("avg_close_1x2", "power", "log_loss"), "f4")

# ------------------------------------------------------------------ models vs market (C3)
add("LogLossMarket", "c3", c3("MARKET", "log_loss"), "f4")
add("RPSMarket", "c3", c3("MARKET", "rps"), "f4")
for m, tag in (("elo", "Elo"), ("pi", "Pi"), ("elo_pi", "EloPi"), ("dc", "DC"), ("lr", "LR"), ("lgbm", "LGBM"), ("ens", "Ens")):
    add(f"DLL{tag}", "c3", c3(m, "dLL"), "f4s")
    add(f"DLL{tag}Lo", "c3", c3(m, "dLL_lo"), "f4s")
    add(f"DLL{tag}Hi", "c3", c3(m, "dLL_hi"), "f4s")
add("DLLBest", "c3", "d.dLL.min()", "f4s")
add("DLLWorst", "c3", "d.dLL.max()", "f4s")
add("DLLEnsSE", "c3", "(" + c3("ens", "dLL_hi") + "-" + c3("ens", "dLL_lo") + ")/3.92", "f4")
add("DLLEnsZ", "c3", c3("ens", "dLL") + "/((" + c3("ens", "dLL_hi") + "-" + c3("ens", "dLL_lo") + ")/3.92)", "f0")
add("DLLOUBest", "c3ou", "d.dLL.min()", "f4s")
add("DLLOUWorst", "c3ou", "d.dLL.max()", "f4s")
add("CalSlopeEloPi", "c3", c3("elo_pi", "cal_slope"), "f2")
add("CalSlopeLGBM", "c3", c3("lgbm", "cal_slope"), "f2")
add("CalSlopeMarket", "c3", c3("MARKET", "cal_slope"), "f2")
add("DevBlendB", "fb", "d['blend_b']", "f3s")
add("DevBlendBSE", "fb", "d['blend_b_se']", "f3")
add("DevBlendN", "fb", "d['n']", "int")
add("DevOOSBlendEns", "c3b", "d[d.model=='ens'].oos_blend_minus_market.iloc[0]", "f5s")
add("DevOOSBlendEnsP", "c3b", "d[d.model=='ens'].p_vs_market.iloc[0]", "p")
add("DevOOSBlendMinB", "c3b", "d.full_b.min()", "f3s")
add("DevOOSBlendMaxB", "c3b", "d.full_b.max()", "f3s")
add("ExpHoldoutBSE", "fb", "d['b_se_holdout_expected']", "f2")
add("PowerBQuarter", "fb", "d['power_b']['0.25']", "pct0")
add("PowerBFourTenths", "fb", "d['power_b']['0.4']", "pct0")
add("PFailIfDev", "fb", "d['p_failure_criterion_if_b_equals_dev']", "pct0")

# ------------------------------------------------------------------ strategy search
add("NVariantsRebuilt", "gspa", "d.K.iloc[0]", "int")
add("NWeeksDev", "gspa", "d.T_weeks.iloc[0]", "int")
add("GlobalRCp", "gspa", "d.rc_p.iloc[0]", "p")
add("GlobalSPAp", "gspa", "d.spa_p_consistent.iloc[0]", "p")
add("GlobalSPApLo", "gspa", "d.spa_p_lower.iloc[0]", "p")
add("GlobalSPApUp", "gspa", "d.spa_p_upper.iloc[0]", "p")
add("GlobalCLVSPAp", "gspa", "d.spa_p_consistent.iloc[1]", "p")
add("NCLVVariants", "gspa", "d.K.iloc[1]", "int")
add("NNegROISig", "allv", "((d.roi<0)&(d.roi_p_holm_all<0.05)).sum()", "int")
add("NPosROISig", "allv", "((d.roi>0)&(d.roi_p_holm_all<0.05)).sum()", "int")
add("NPosCLVSig", "allv", "((d.clv>0)&(d.clv_p_holm_all<0.05)).sum()", "int")
add("NCFourVariants", "allv", "d.strategy.str.startswith('C4').sum()", "int")
add("NESixVariants", "allv", "d.strategy.str.startswith('E6').sum()", "int")
add("NESevenVariants", "allv", "d.strategy.str.startswith('E7').sum()", "int")
add("NSTwoVariants", "s2v", "len(d)", "int")
add("NSTwoImpl", "s2v", "(d.family=='implementable').sum()", "int")
add("STwoSPAROIp", "s2spa", "d[(d.metric=='roi')&(d.family=='all60')].spa_p_consistent.iloc[0]", "p")
add("STwoSPAROIpGettable", "s2spa", "d[(d.metric=='roi')&(d.family=='gettable48')].spa_p_consistent.iloc[0]", "p")
add("NGettable", "s2spa", "d[(d.metric=='roi')&(d.family=='gettable48')].K.iloc[0]+1", "int")
add("BestRealROI", "s2v", s2("1X2|P0|max_cap5|pre", "roi"), "pct1s")
add("BestRealROILo", "s2v", s2("1X2|P0|max_cap5|pre", "roi_lo"), "pct1s")
add("BestRealROIHi", "s2v", s2("1X2|P0|max_cap5|pre", "roi_hi"), "pct1s")
add("BestRealN", "s2v", s2("1X2|P0|max_cap5|pre", "n_bets"), "int")
add("OutlierShareMin", "outl", "d.share_outlier_bets.min()", "pct0")
add("OutlierShareMax", "outl", "d.share_outlier_bets.max()", "pct0")
add("MaxRawPZeroROI", "outl", "d[d.strategy=='1X2|P0|max_raw|pre'].pl_total.iloc[0]", "f1s")
add("MaxRawPZeroROIFromOutl", "outl", "d[d.strategy=='1X2|P0|max_raw|pre'].pl_from_outliers.iloc[0]", "f1s")
add("CSoftDevN", "bt", bt("C-SOFT", "n_bets"), "int")
add("CSoftDevCLV", "bt", bt("C-SOFT", "clv"), "pct2s")
add("CSoftDevCLVLo", "bt", bt("C-SOFT", "clv_lo"), "pct2s")
add("CSoftDevCLVHi", "bt", bt("C-SOFT", "clv_hi"), "pct2s")
add("CSoftDevROI", "bt", bt("C-SOFT", "roi"), "pct1s")
add("CSoftDevROILo", "bt", bt("C-SOFT", "roi_lo"), "pct1s")
add("CSoftDevROIHi", "bt", bt("C-SOFT", "roi_hi"), "pct1s")
add("CSoftDevOdds", "bt", bt("C-SOFT", "avg_odds"), "f2")
add("CSoftDevCLVShin", "s2b", s2("1X2|P0|soft_best|pre", "clv_shin_pin"), "pct2s")
add("CSoftDevCLVProp", "s2b", s2("1X2|P0|soft_best|pre", "clv_prop_pin"), "pct2s")
add("CSoftDevCLVAvgClose", "s2b", s2("1X2|P0|soft_best|pre", "clv_power_avgclose"), "pct2s")
add("HDisDevN", "bt", bt("H-DISAGREE", "n_bets"), "int")
add("HDisDevROI", "bt", bt("H-DISAGREE", "roi"), "pct1s")
add("HDisDevROILo", "bt", bt("H-DISAGREE", "roi_lo"), "pct1s")
add("HDisDevROIHi", "bt", bt("H-DISAGREE", "roi_hi"), "pct1s")
add("HDisDevCLV", "bt", bt("H-DISAGREE", "clv"), "pct1s")
add("HDisDevCLVLo", "bt", bt("H-DISAGREE", "clv_lo"), "pct1s")
add("HDisDevCLVHi", "bt", bt("H-DISAGREE", "clv_hi"), "pct1s")
add("FavDevCLV", "bt", bt("REF-FAV", "clv"), "pct1s")
add("FavDevROI", "bt", bt("REF-FAV", "roi"), "pct1s")
add("CFourAllCLV", "c4", "d[(d.model=='ALL_OUTCOMES')&(d.market=='1X2')&(d.price=='pinnacle_pre')].mean_fair_clv.iloc[0]", "pct1s")
add("CFourAllN", "c4", "d[(d.model=='ALL_OUTCOMES')&(d.market=='1X2')&(d.price=='pinnacle_pre')].n_bets.iloc[0]", "int")
add("PlcHDisRand", "plc", "d[(d.strategy=='H-DISAGREE')&(d.placebo=='random_outcome')].clv.iloc[0]", "pct1s")
add("PlcCSoftRand", "plc", "d[(d.strategy=='C-SOFT')&(d.placebo=='random_outcome')].clv.iloc[0]", "pct1s")
add("PlcCSoftAll", "plc", "d[(d.strategy=='C-SOFT')&(d.placebo=='all_outcomes_all_matches')].clv.iloc[0]", "pct1s")
add("PlcCSoftAllN", "plc", "d[(d.strategy=='C-SOFT')&(d.placebo=='all_outcomes_all_matches')].n.iloc[0]", "int")
add("DevMCHDisFiveBoot", "btmc", "d[(d.strategy=='H-DISAGREE')&(d.rule=='fixed_5')&(d['mode']=='bootstrap')&(d.horizon_bets==209)].risk_of_ruin.iloc[0]", "pct0")
add("CSoftExpBets", "btp", bt("C-SOFT", "holdout_bets_expected"), "int")
add("HDisExpBets", "btp", bt("H-DISAGREE", "holdout_bets_expected"), "int")
add("CSoftPowerDev", "btp", bt("C-SOFT", "power_clv_obs"), "pct0")
add("HDisPowerOne", "btp", bt("H-DISAGREE", "power_clv_1pct"), "pct0")
add("HDisPowerTwo", "btp", bt("H-DISAGREE", "power_clv_2pct"), "pct0")
add("HDisPowerROIFour", "btp", bt("H-DISAGREE", "power_roi_4pct"), "pct0")

# ------------------------------------------------------------------ holdout: pre-registered results
add("HoTOneN", "ho", T1 + "['n_matches']", "int")
add("HoTOneNPin", "ho", T1 + "['benchmark_sources']['pinnacle_closing']", "int")
add("HoTOneNBfx", "ho", T1 + "['benchmark_sources']['betfair_exchange_closing']", "int")
add("HoTOneNAvg", "ho", T1 + "['benchmark_sources']['market_avg_closing']", "int")
add("HoTOneB", "ho", T1 + "['b']", "f2s")
add("HoTOneBthree", "ho", T1 + "['b']", "f3s")
add("HoTOneBSE", "ho", T1 + "['b_se']", "f3")
add("HoTOneBLo", "ho", T1 + "['b_ci95'][0]", "f2s")
add("HoTOneBHi", "ho", T1 + "['b_ci95'][1]", "f2s")
add("HoTOneZ", "ho", T1 + "['z']", "f2s")
add("HoTOneP", "ho", T1 + "['p_one_sided']", "p")
add("HoTOneHolm", "ho", "d['holm_adjusted_p']['test1']", "p")
add("HoTOneA", "ho", T1 + "['a']", "f2")
add("HoTOneDLL", "ho", T1 + "['raw_dLL_ens_minus_market']['mean_diff']", "f4s")
add("HoTOneDLLLo", "ho", T1 + "['raw_dLL_ens_minus_market']['ci_low']", "f4s")
add("HoTOneDLLHi", "ho", T1 + "['raw_dLL_ens_minus_market']['ci_high']", "f4s")
add("HoTOneFrozen", "ho", T1 + "['frozen_blend_minus_frozen_recal']['mean_diff']", "f4s")
add("HoTOneFrozenLo", "ho", T1 + "['frozen_blend_minus_frozen_recal']['ci_low']", "f4s")
add("HoTOneFrozenHi", "ho", T1 + "['frozen_blend_minus_frozen_recal']['ci_high']", "f4s")
add("HoTOneOU", "ho", T1 + "['ou25_raw_dLL_ens_minus_market']['mean_diff']", "f4s")
add("HoTOneOULo", "ho", T1 + "['ou25_raw_dLL_ens_minus_market']['ci_low']", "f4s")
add("HoTOneOUHi", "ho", T1 + "['ou25_raw_dLL_ens_minus_market']['ci_high']", "f4s")
add("HoTOneDLLPin", "ho", T1 + "['raw_dLL_by_benchmark_source']['pinnacle_closing']['mean']", "f4s")
add("HoTOneDLLBfx", "ho", T1 + "['raw_dLL_by_benchmark_source']['betfair_exchange_closing']['mean']", "f4s")
add("HoTOneSharpN", "ho", T1 + "['sharpness_common_matches']['n']", "int")
add("HoTOneSharpPin", "ho", T1 + "['sharpness_common_matches']['pinnacle']", "f4")
add("HoTOneSharpBfx", "ho", T1 + "['sharpness_common_matches']['betfair_exchange']", "f4")
add("HoTOneSharpAvg", "ho", T1 + "['sharpness_common_matches']['market_avg']", "f4")
for t, T, tag in (("test2", T2, "Two"), ("test3", T3, "Three")):
    add(f"Ho{tag}N", "ho", T + "['n_bets']", "int")
    add(f"Ho{tag}Weeks", "ho", T + "['clv_test']['clusters']", "int")
    add(f"Ho{tag}CLV", "ho", T + "['clv_test']['mean']", "pct2s" if tag == "Three" else "pct1s")
    add(f"Ho{tag}CLVLo", "ho", T + "['clv_test']['ci_lo']", "pct2s" if tag == "Three" else "pct1s")
    add(f"Ho{tag}CLVHi", "ho", T + "['clv_test']['ci_hi']", "pct2s" if tag == "Three" else "pct1s")
    add(f"Ho{tag}CLVSE", "ho", T + "['clv_test']['se']", "pct2")
    add(f"Ho{tag}CLVt", "ho", T + "['clv_test']['t']", "f2s")
    add(f"Ho{tag}P", "ho", T + "['clv_test']['p_one_sided']", "p")
    add(f"Ho{tag}Holm", "ho", f"d['holm_adjusted_p']['{t}']", "p")
    add(f"Ho{tag}ROI", "ho", T + "['summary']['roi']", "pct1s")
    add(f"Ho{tag}ROILo", "ho", T + "['summary']['roi_lo']", "pct1s")
    add(f"Ho{tag}ROIHi", "ho", T + "['summary']['roi_hi']", "pct1s")
    add(f"Ho{tag}ROIP", "ho", T + "['summary']['roi_p']", "p")
    add(f"Ho{tag}Odds", "ho", T + "['summary']['avg_odds']", "f2")
    add(f"Ho{tag}WinRate", "ho", T + "['summary']['win_rate']", "pct1")
    add(f"Ho{tag}BEWinRate", "ho", T + "['summary']['breakeven_win_rate']", "pct1")
    add(f"Ho{tag}NPinClose", "ho", T + "['close_sources']['pinnacle_closing']", "int")
add("HoThreeNOneX", "ho", T3 + "['price_books']['1xbet']", "int")
add("HoThreeShareOneX", "ho", T3 + "['price_books']['1xbet']/" + T3 + "['n_bets']", "pct0")
add("HoTwoNSeasonOne", "ho", T2 + "['by_season']['2425']['n']", "int")
add("HoTwoNSeasonTwo", "ho", T2 + "['by_season']['2526']['n']", "int")

# monte carlo and realised paths (holdout, committed outputs of the run)
for t, tag in (("mc2", "Two"), ("mc3", "Three")):
    for rule, rt in (("fixed_5", "Five"), ("flat_1pct", "One"), ("flat_2pct", "TwoPct")):
        for mode, mt in (("bootstrap", "Boot"), ("market", "Mkt")):
            add(f"MC{tag}{rt}{mt}Ruin", t, mc(rule, mode, "risk_of_ruin"), "pct1")
            add(f"MC{tag}{rt}{mt}Loss", t, mc(rule, mode, "p_loss"), "pct0")
            add(f"MC{tag}{rt}{mt}Med", t, mc(rule, mode, "final_median"), "usd")
for t, tag in (("path2", "Two"), ("path3", "Three")):
    add(f"Path{tag}FiveRuinAt", t, path("fixed_5", "ruined_at_bet"), "int")
    add(f"Path{tag}FiveFinal", t, path("fixed_5", "final"), "usd")
    add(f"Path{tag}OneFinal", t, path("flat_1pct", "final"), "usd")
    add(f"Path{tag}OneProfit", t, path("flat_1pct", "profit"), "usd")
    add(f"Path{tag}OneDD", t, path("flat_1pct", "max_dd_pct"), "pct0")
    add(f"Path{tag}TwoFinal", t, path("flat_2pct", "final"), "usd")

# ------------------------------------------------------------------ holdout: exploratory (post hoc)
for key, tag in (("2425", "SOne"), ("2526", "STwo")):
    add(f"Xp{tag}N", "hox", hx("C-SOFT", "season", key, "n"), "int")
    add(f"Xp{tag}CLV", "hox", hx("C-SOFT", "season", key, "clv"), "pct1s")
    add(f"Xp{tag}CLVLo", "hox", hx("C-SOFT", "season", key, "clv_lo"), "pct1s")
    add(f"Xp{tag}CLVHi", "hox", hx("C-SOFT", "season", key, "clv_hi"), "pct1s")
    add(f"XpTwo{tag}CLV", "hox", hx("H-DISAGREE", "season", key, "clv"), "pct1s")
for key, tag in (("pinnacle_closing", "Pin"), ("betfair_exchange_closing", "Bfx"), ("market_avg_closing", "Avg")):
    add(f"XpBench{tag}N", "hox", hx("C-SOFT", "close_source", key, "n"), "int")
    add(f"XpBench{tag}CLV", "hox", hx("C-SOFT", "close_source", key, "clv"), "pct1s")
    add(f"XpBench{tag}CLVLo", "hox", hx("C-SOFT", "close_source", key, "clv_lo"), "pct1s")
    add(f"XpBench{tag}CLVHi", "hox", hx("C-SOFT", "close_source", key, "clv_hi"), "pct1s")
for key, tag in (("1xbet", "OneX"), ("bet365", "BThree"), ("betmgm", "MGM")):
    add(f"XpBook{tag}N", "hox", hx("C-SOFT", "price_book", key, "n"), "int")
    add(f"XpBook{tag}CLV", "hox", hx("C-SOFT", "price_book", key, "clv"), "pct1s")
    add(f"XpBook{tag}CLVLo", "hox", hx("C-SOFT", "price_book", key, "clv_lo"), "pct1s")
    add(f"XpBook{tag}CLVHi", "hox", hx("C-SOFT", "price_book", key, "clv_hi"), "pct1s")
for key, tag in (("excluding 1xBet", "NoOneX"), ("Pinnacle benchmark, 2025/26", "PinSTwo"),
                 ("non-Pinnacle benchmark, 2025/26", "NonPinSTwo")):
    add(f"Xp{tag}N", "hox", hx("C-SOFT", "subset", key, "n"), "int")
    add(f"Xp{tag}CLV", "hox", hx("C-SOFT", "subset", key, "clv"), "pct1s")
    add(f"Xp{tag}CLVLo", "hox", hx("C-SOFT", "subset", key, "clv_lo"), "pct1s")
    add(f"Xp{tag}CLVHi", "hox", hx("C-SOFT", "subset", key, "clv_hi"), "pct1s")
add("XpNoOneXP", "hox", hx("C-SOFT", "subset", "excluding 1xBet", "clv_p"), "p")
add("XpLeagueMinCLV", "hox", "d[(d.test=='C-SOFT')&(d.by=='league')].clv.min()", "pct1s")
add("XpLeagueMaxCLV", "hox", "d[(d.test=='C-SOFT')&(d.by=='league')].clv.max()", "pct1s")
add("XpNLeaguesPos", "hox", "(d[(d.test=='C-SOFT')&(d.by=='league')].clv>0).sum()", "int")
add("XpTwoLeagueMaxCLV", "hox", "d[(d.test=='H-DISAGREE')&(d.by=='league')].clv.max()", "pct1s")
add("DevBookInterwettenN", "dbook", "d[d.key=='interwetten'].n.iloc[0]", "int")
add("DevBookInterwettenShare", "dbook", "d[d.key=='interwetten'].n.iloc[0]/d.n.sum()", "pct0")

# ------------------------------------------------------------------ theory / exploratory computations
for k, tag in (("test2_holdout", "HoTwo"), ("test3_holdout", "HoThree"), ("H-DISAGREE_dev", "DevHDis"), ("C-SOFT_dev", "DevCSoft")):
    add(f"Th{tag}Z", "th", f"d['{k}']['z_roi_minus_clv_cluster']", "f2s")
    add(f"Th{tag}Pz", "th", f"d['{k}']['p_two_sided_cluster']", "p")
    add(f"Th{tag}WinRate", "th", f"d['{k}']['win_rate']", "pct1")
    add(f"Th{tag}PClose", "th", f"d['{k}']['mean_p_close']", "pct1")
    add(f"Th{tag}ZWins", "th", f"d['{k}']['z_wins']", "f2s")
    add(f"Th{tag}SDUnit", "th", f"d['{k}']['sd_unit_return']", "f2")
    add(f"Th{tag}SERoi", "th", f"d['{k}']['se_roi_indep']", "pct1")
add("ThHoThreeKelly", "th", "d['test3_holdout']['kelly_fstar']", "pct2")
add("ThHoThreeKellyApprox", "th", "d['test3_holdout']['kelly_fstar_approx']", "pct2")
add("ThHoThreeVar", "th", "d['test3_holdout']['mean_var_unit']", "f2")
add("ThDevCSoftKelly", "th", "d['C-SOFT_dev']['kelly_fstar']", "pct2")
add("ThHoThreeGOne", "th", "d['test3_holdout']['growth_per_bet']['0.0100']*1e4", "f2s")
add("ThHoThreeGTwo", "th", "d['test3_holdout']['growth_per_bet']['0.0200']*1e4", "f2s")
add("ThHoThreeGFive", "th", "d['test3_holdout']['growth_per_bet']['0.1667']*1e2", "f2s")
add("ThHoThreeGKelly", "th", "max(d['test3_holdout']['growth_per_bet'].values())*1e4", "f2s")
add("ThRuinSix", "th", "d['test3_holdout']['ruin_diffusion']['6']", "pct0")
add("ThRuinHundred", "th", "d['test3_holdout']['ruin_diffusion']['100']", "pct0")
add("ThRuinFifty", "th", "d['test3_holdout']['ruin_diffusion']['50']", "pct0")
add("NoiseSDTwoK", "noise", "d[(d.odds==2.0)&(d.n==1000)].sd_roi.iloc[0]", "pct1")
add("NoiseHWTwoThreeFifty", "noise", "d[(d.odds==2.0)&(d.n==350)].ci95_halfwidth.iloc[0]", "pct1")
add("NeedROIOneTwoSix", "need", "d[(d.odds==2.6)&(d.edge==0.01)].n_roi.iloc[0]", "int")
add("NeedCLVOneTwoSix", "need", "d[(d.odds==2.6)&(d.edge==0.01)].n_clv.iloc[0]", "int")
add("NeedRatio", "need", "d[(d.odds==2.6)&(d.edge==0.01)].n_roi.iloc[0]/d[(d.odds==2.6)&(d.edge==0.01)].n_clv.iloc[0]", "f0")
add("MDETOneB", "pw", "d['mde']['0.0500']['test1_b']", "f2")
add("MDETwoCLV", "pw", "d['mde']['0.0500']['test2_clv']", "pct1")
add("MDEThreeCLV", "pw", "d['mde']['0.0500']['test3_clv']", "pct2")
add("MDEThreeROI", "pw", "d['mde']['0.0500']['test3_roi']", "pct1")
add("MDETwoROI", "pw", "d['mde']['0.0500']['test2_roi']", "pct1")
add("SDCLVThree", "pw", "d['sd_clv_test3_holdout']", "f3")

# ------------------------------------------------------------------ tuned hyperparameters and configuration
SOURCES.update({"c2r": P3 / "c2_ratings_best.json", "c2d": P3 / "c2_dc_best.json", "c2m": P3 / "c2_ml_best.json",
                "cfg": P3.parents[2] / "config" / "settings.yaml"})
add("HypEloK", "c2r", "d['elo']['k']", "int")
add("HypEloHFA", "c2r", "d['elo']['home_adv']", "int")
add("HypEloLambda", "c2r", "d['elo']['gd_lambda']", "f2")
add("HypPiLambda", "c2r", "d['pi']['lam']", "f3")
add("HypPiGamma", "c2r", "d['pi']['gamma']", "f1")
add("HypPiReg", "c2r", "d['pi']['season_regression']", "f1")
add("HypRatingConfigs", "c2r", "d['n_configs_evaluated']", "int")
add("HypDCXi", "c2d", "d['xi']", "f4")
add("HypDCHalfLife", "c2d", "math.log(2)/d['xi']/365.25", "f1")
add("HypDCKappa", "c2d", "d['l2']", "int")
add("HypDCFits", "c2d", "d['eval_fits']", "int")
add("HypDCRhoMean", "c2d", "d['rho_mean']", "f3s")
add("HypDCHome", "c2d", "d['home_mean']", "f2")
add("HypLGBMLeaves", "c2m", "d['1X2']['lgbm_num_leaves']", "int")
add("HypLGBMTrees", "c2m", "d['1X2']['lgbm_n_est']", "int")
add("HypLGBMTreesOU", "c2m", "d['OU25']['lgbm_n_est']", "int")
add("HypLRC", "c2m", "d['1X2']['lr_C']", "f3")
add("CfgBankroll", "cfg", "d['bankroll']['starting']", "usd0")
add("CfgStake", "cfg", "d['bankroll']['fixed_stake']", "usd0")
add("CfgStakePct", "cfg", "d['bankroll']['fixed_stake']/d['bankroll']['starting']", "pct1")
add("CfgCommission", "cfg", "d['exchange_commission']", "pct0")
SOURCES.update({"roadmap": P3.parents[2] / "docs" / "ROADMAP.md"})
add("NTally", "roadmap", "int(__import__('re').search(r'Total strategy variants tried: ([0-9]+)', d).group(1))", "int")
SOURCES.update({"dq": P3.parents[1] / "data_quality_report.md"})
add("DQChecked", "dq", "int(__import__('re').search(r'League-seasons checked: ([0-9]+)', d).group(1))", "int")
add("DQFailed", "dq", "int(__import__('re').search(r'Failed checks: ([0-9]+)', d).group(1))", "int")
add("DQFailedExCov", "dq", "int(__import__('re').search(r'Failed checks: [0-9]+ [(]([0-9]+) excluding', d).group(1))", "int")
add("DQRowsOverround", "dq", "len(__import__('re').findall(r'implausible_overround', d.split('## Closing')[0]))", "int")
add("StakeOverKelly", "th", "0.01/d['test3_holdout']['kelly_fstar']", "f1")
add("FiveOverKelly", "th", "(5/30)/d['test3_holdout']['kelly_fstar']", "f0")
add("ExpUnitsSeason", "th", "d['test3_holdout']['n']/2*d['test3_holdout']['clv']", "f1")
add("SDUnitsSeason", "th", "(d['test3_holdout']['n']/2)**0.5*d['test3_holdout']['sd_unit_return']", "f0")
add("BetsPerSeasonThree", "th", "d['test3_holdout']['n']/2", "int")
SOURCES.update({"spa": DATA / "spa_size.json", "prereg": P3.parents[2] / "docs" / "PREREGISTRATION.md",
                "alog": P3.parents[1] / "holdout_access.log"})
add("SizeRC", "spa", "d['size_rc']", "pct1")
add("SizeSPA", "spa", "d['size_spa']", "pct1")
add("SizeN", "spa", "d['n_datasets']", "int")
add("NFrozenFiles", "prereg", "len(__import__('re').findall(r'[|] `([^`]+)` [|] `([0-9a-f]{64})` [|]', d))", "int")
add("NAccessLog", "alog", "len(d.strip().splitlines())", "int")
# ---- revision: claimed-edge analysis, original two-test family, Bonferroni context
add("XpEdgeFiveN", "hox", hx("C-SOFT", "edge_band", "5%+", "n"), "int")
add("XpNoEdgeFiveCLV", "hox", hx("C-SOFT", "subset", "excluding claimed edge 5%+", "clv"), "pct2s")
add("XpNoEdgeFiveCLVLo", "hox", hx("C-SOFT", "subset", "excluding claimed edge 5%+", "clv_lo"), "pct2s")
add("XpNoEdgeFiveCLVHi", "hox", hx("C-SOFT", "subset", "excluding claimed edge 5%+", "clv_hi"), "pct2s")
add("XpEdgeLowN", "hox", hx("C-SOFT", "edge_band", "0-1%", "n"), "int")
add("XpEdgeLowCLV", "hox", hx("C-SOFT", "edge_band", "0-1%", "clv"), "pct1s")
add("XpEdgeMidCLV", "hox", hx("C-SOFT", "edge_band", "1-2%", "clv"), "pct1s")
add("XpOneXLowEdgeCLV", "hox", hx("C-SOFT", "book_x_edge", "1xBet / 0-1%", "clv"), "pct1s")
add("XpOneXLowEdgeCLVLo", "hox", hx("C-SOFT", "book_x_edge", "1xBet / 0-1%", "clv_lo"), "pct1s")
add("XpOneXLowEdgeCLVHi", "hox", hx("C-SOFT", "book_x_edge", "1xBet / 0-1%", "clv_hi"), "pct1s")
add("XpOtherLowEdgeCLV", "hox", hx("C-SOFT", "book_x_edge", "other / 0-1%", "clv"), "pct1s")
add("XpOtherLowEdgeCLVLo", "hox", hx("C-SOFT", "book_x_edge", "other / 0-1%", "clv_lo"), "pct1s")
add("XpOtherLowEdgeCLVHi", "hox", hx("C-SOFT", "book_x_edge", "other / 0-1%", "clv_hi"), "pct1s")
add("XpOneXShareCLVSum", "hox", hx("C-SOFT", "subset", "1xBet only", "clv_sum") + "/(" + hx("C-SOFT", "subset", "1xBet only", "clv_sum")
    + "+" + hx("C-SOFT", "subset", "excluding 1xBet", "clv_sum") + ")", "pct0")
add("HolmTwoFamOne", "ho", "min(1.0, 2*min(" + T1 + "['p_one_sided']," + T2 + "['clv_test']['p_one_sided']))"
    " if " + T1 + "['p_one_sided'] <= " + T2 + "['clv_test']['p_one_sided'] else max(min(1.0, 2*" + T2 + "['clv_test']['p_one_sided']), "
    + T1 + "['p_one_sided'])", "p")
add("BonfAll", "roadmap", "0.05/(int(__import__('re').search(r'Total strategy variants tried: ([0-9]+)', d).group(1))+3)", "p")

# ---- revision 2: bookmaker presence by season (pre-closing 1X2 quotes, share of matches)
SOURCES.update({"books": DATA / "books_share_by_season.csv"})
add("OneXShareSOne", "books", "d[d.season=='2425']['1xbet'].iloc[0]", "pct0")
add("OneXShareSTwo", "books", "d[d.season=='2526']['1xbet'].iloc[0]", "pct0")
add("XpSOneNoOneXN", "hox", hx("C-SOFT", "subset", "2024/25 excluding 1xBet", "n"), "int")
add("XpSOneNoOneXCLV", "hox", hx("C-SOFT", "subset", "2024/25 excluding 1xBet", "clv"), "pct1s")
add("XpSOneNoOneXCLVLo", "hox", hx("C-SOFT", "subset", "2024/25 excluding 1xBet", "clv_lo"), "pct1s")
add("XpSOneNoOneXCLVHi", "hox", hx("C-SOFT", "subset", "2024/25 excluding 1xBet", "clv_hi"), "pct1s")

# ---- README showcase (top-level README.md, rendered from paper/readme/README.template.md by make_showcase.py)
SOURCES.update({"e7": P3 / "c6_e7_low_odds.csv"})
add("RdNSuccess", "ho", "sum(v == 'SUCCESS' for v in d['verdict'].values())", "int")
add("RdNFailure", "ho", "sum(v == 'FAILURE' for v in d['verdict'].values())", "int")
for mkt, price, tag in (("1X2", "pinnacle_pre", "PinOneXTwo"), ("1X2", "avg_pre", "AvgOneXTwo"),
                        ("OU25", "pinnacle_pre", "PinOU"), ("OU25", "avg_pre", "AvgOU")):
    sel = f"d[(d.market=='{mkt}')&(d.price=='{price}')&(d.model=='ALL_OUTCOMES')]"
    add(f"RdAll{tag}ROI", "c4", sel + ".roi_pre.iloc[0]", "pct1s")
    add(f"RdAll{tag}N", "c4", sel + ".n_bets.iloc[0]", "int")
for thr, tag in ((0.0, "Zero"), (0.10, "Ten")):
    sel = f"d[(d.market=='1X2')&(d.price=='pinnacle_pre')&(d.model=='ens')&(d.threshold=={thr})]"
    add(f"RdEnsEdge{tag}CLV", "c4", sel + ".mean_fair_clv.iloc[0]", "pct1s")
    add(f"RdEnsEdge{tag}N", "c4", sel + ".n_bets.iloc[0]", "int")
add("RdEdgeVariantsNeg", "c4", "(d[d.model!='ALL_OUTCOMES'].clv_hi < 0).sum()", "int")
add("RdEdgeVariantsAll", "c4", "(d.model!='ALL_OUTCOMES').sum()", "int")
FAV = "d[(d['range']=='1.10-1.30')&(d['filter']=='all')&(d['price']=='{p}')]"
add("RdFavN", "e7", FAV.format(p="o_pc") + ".n_bets.iloc[0]", "int")
add("RdFavWin", "e7", FAV.format(p="o_pc") + ".win_rate.iloc[0]", "pct0")
add("RdFavBreakeven", "e7", FAV.format(p="o_pc") + ".breakeven.iloc[0]", "pct0")
add("RdFavROIPin", "e7", FAV.format(p="o_pc") + ".roi.iloc[0]", "pct1s")
add("RdFavROIAvg", "e7", FAV.format(p="o_ac") + ".roi.iloc[0]", "pct1s")
add("RdFavROIAvgLo", "e7", FAV.format(p="o_ac") + ".roi_lo.iloc[0]", "pct1s")
add("RdFavROIAvgHi", "e7", FAV.format(p="o_ac") + ".roi_hi.iloc[0]", "pct1s")
add("RdFavNAvg", "e7", FAV.format(p="o_ac") + ".n_bets.iloc[0]", "int")
add("RdNModels", "c3", "(d.model!='MARKET').sum()", "int")
add("RdNModelsWorse", "c3", "((d.model!='MARKET')&(d.dLL_lo>0)).sum()", "int")
