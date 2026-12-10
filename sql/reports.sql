-- Report 1: auditable historic bank capital ratios, not mixed with standalone NPAs
WITH cap AS (SELECT metric_id,value_num FROM metric WHERE scope_id='bank_capital')
SELECT (SELECT value_num FROM cap WHERE metric_id='bank_cet1')/(SELECT value_num FROM cap WHERE metric_id='bank_rwa') AS cet1_computed,
 (SELECT value_num FROM cap WHERE metric_id='bank_capital')/(SELECT value_num FROM cap WHERE metric_id='bank_rwa') AS crar_computed;
-- Report 2: quarter/year observations; LAG compares previous available observation, not necessarily one quarter
SELECT period,gnpa_ratio,nnpa_ratio,pcr_reported,10000*(gnpa_ratio-LAG(gnpa_ratio) OVER(ORDER BY period)) AS change_bps FROM bank_quality ORDER BY period;
-- Report 3: probability-weighted ECL by default year; cumulative is lifetime through the selected year
WITH annual AS (SELECT year,SUM(weighted_ecl) AS weighted_ecl FROM v_ecl GROUP BY year)
SELECT year,weighted_ecl,SUM(weighted_ecl) OVER(ORDER BY year) AS cumulative_ecl FROM annual;
-- Report 4: scenario-level ECL; do not add unweighted scenarios
SELECT scenario,MAX(weight) AS scenario_weight,SUM(ecl) AS lifetime_ecl,SUM(weighted_ecl) AS weighted_contribution FROM v_ecl GROUP BY scenario;
-- Report 5: account and exposure transition rates (window function in view)
SELECT * FROM v_roll_rate ORDER BY from_bucket,to_bucket;
-- Report 6: synthetic sector exposures and concentration rank
SELECT *,exposure/SUM(exposure) OVER() AS exposure_share,DENSE_RANK() OVER(ORDER BY exposure DESC) AS exposure_rank FROM v_sector_quality;
-- Report 7: HHI of fictional sectors
WITH shares AS (SELECT exposure/SUM(exposure) OVER() AS share FROM v_sector_quality) SELECT SUM(share*share) AS hhi FROM shares;
-- Report 8: vintage rates including unseasoned nulls
SELECT cohort_month,mob,cohort_size,cumulative_rate FROM vintage ORDER BY cohort_month,mob;
-- Report 9: downgrade transitions (default ordered separately)
WITH ranked AS (SELECT *,CASE from_grade WHEN 'D' THEN 6 ELSE CAST(SUBSTR(from_grade,2) AS INTEGER) END AS a,CASE to_grade WHEN 'D' THEN 6 ELSE CAST(SUBSTR(to_grade,2) AS INTEGER) END AS b FROM grade_migration)
SELECT from_grade,SUM(CASE WHEN b>a THEN probability ELSE 0 END) AS downgrade_rate FROM ranked GROUP BY from_grade;
-- Report 10: choose champion ONLY by development CV, not test ranking
SELECT model,cv_auc,test_auc,gini,ks,ap,cal_brier,RANK() OVER(ORDER BY cv_auc DESC) AS development_rank FROM ml_model ORDER BY development_rank;
-- Report 11: independently calculate Brier and confusion matrix from saved scores
SELECT model,AVG((probability-target)*(probability-target)) AS brier,SUM(CASE WHEN target=1 AND probability>=.5 THEN 1 ELSE 0 END) AS tp,SUM(CASE WHEN target=0 AND probability>=.5 THEN 1 ELSE 0 END) AS fp FROM ml_prediction JOIN ml_observation USING(row_id) GROUP BY model;
-- Report 12: all local SHAP predictions reconcile
SELECT row_id,background,prediction,background+SUM(contribution) AS reconstructed,background+SUM(contribution)-prediction AS residual FROM shap_explanation JOIN shap_contribution USING(row_id) GROUP BY row_id;
-- Report 13: open evidence by case, including reason counts without fan-out
WITH e AS (SELECT case_id,SUM(CASE WHEN status!='DEMO VERIFIED' THEN 1 ELSE 0 END) AS open_gates FROM evidence GROUP BY case_id),r AS (SELECT case_id,COUNT(*) AS reason_count FROM reason GROUP BY case_id)
SELECT a.case_id,a.route,a.dscr,a.diagnostic_cap,COALESCE(e.open_gates,0) AS open_gates,COALESCE(r.reason_count,0) AS reason_count FROM application a LEFT JOIN e USING(case_id) LEFT JOIN r USING(case_id) ORDER BY a.case_id;
-- Report 14: fictional review queue, no approval
SELECT route,COUNT(*) AS applications,AVG(dscr) AS mean_dscr FROM application GROUP BY route;
-- Report 15: baseline audit events with running counts (live review records remain separate)
SELECT seq,case_id,action,utc_timestamp,COUNT(*) OVER(PARTITION BY case_id ORDER BY seq) AS case_event_number FROM audit_event ORDER BY seq;
