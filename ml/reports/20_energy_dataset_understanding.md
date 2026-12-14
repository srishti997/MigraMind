# Appliances Energy Prediction: dataset understanding

## Objective
Understand the structure and quality of real appliance-energy measurements before any modeling.

## Dataset and citation
Candanedo, L. (2017), *Appliances Energy Prediction*, UCI Machine Learning Repository, DOI [10.24432/C5VC8G](https://doi.org/10.24432/C5VC8G). UCI lists CC BY 4.0. Related research: Candanedo, Feldheim and Deramaix (2017), *Energy and Buildings* 140, 81?97, DOI [10.1016/j.enbuild.2017.01.083](https://doi.org/10.1016/j.enbuild.2017.01.083). The data describe one low-energy house; UCI reports some weather measurements were interpolated.

## Tools and concepts
Python 3.12.10, pandas 3.1.2, NumPy 2.5.5, Matplotlib 3.11.2, Seaborn 0.13.2. Studied table structure, data types, target and predictors, missingness, duplicates, temporal ordering, descriptive statistics and plots.

## Method
Read the single CSV directly from the ZIP without extraction. Computed summary statistics and inspected the time series; no models were trained.

## Actual observations
- Shape: 19,735 rows by 29 columns.
- Columns: date, Appliances, lights, T1, RH_1, T2, RH_2, T3, RH_3, T4, RH_4, T5, RH_5, T6, RH_6, T7, RH_7, T8, RH_8, T9, RH_9, T_out, Press_mm_hg, RH_out, Windspeed, Visibility, Tdewpoint, rv1, rv2.
- Target: Appliances, energy in watt-hours per recorded interval.
- Missing cells: 0; duplicate full rows: 0; duplicate parsed timestamps: 0; invalid parsed timestamps: 0.
- Coverage: 2016-01-11 17:00:00 to 2016-05-27 18:00:00, timezone unspecified. Nondecreasing order: True.
- Consecutive timestamp interval counts: {Timedelta('0 days 00:10:00'): 19734}.
- Target mean: 97.69 Wh; median: 60.00 Wh; minimum: 10 Wh; maximum: 1080 Wh.

## Limitations and conclusion
The data cover one home and a limited historic period; generalization, sensor accuracy and future feature availability have not been established. The ZIP was not authenticated against a publisher checksum. Weather interpolation and time dependence must be addressed in later evaluation. This exploratory analysis does not establish model performance.

## Learning outcomes
Loaded a CSV from an archive; examined dimensions, types, target, missingness, duplicate and time checks; and interpreted descriptive and visual summaries without claiming prediction.
