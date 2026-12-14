# Next-interval appliance-energy feature engineering

## Objective and source
Predict appliance energy in Wh at t+10 minutes using information available at cutoff t. Source: Candanedo (2017), [UCI Appliances Energy Prediction](https://doi.org/10.24432/C5VC8G), CC BY 4.0. No model was trained and no migraine participant data was used.

## Definitions and method
Use y(t), lagged y at 10/20/30/60 minutes, mean/sample standard deviation/minimum/maximum over trailing 3/6/18 observations ending at t, and cutoff hour, weekday, weekend and sine/cosine encodings. Lag k is y(t-k*10 min); the window mean sums y(t-j*10 min) over j=0..w-1 and divides by w. `rv1` and `rv2` are documented random test variables and are excluded. Other sensors and weather are excluded because availability at cutoff is unverified.

## Actual results
- Predictors: 24; complete rows before partition exclusions: 19,717; eligible: 19,715; excluded at boundaries: 2.
- Training cutoffs 2016-01-11 19:50:00 to 2016-04-16 15:00:00; 13,796 rows; last target 2016-04-16 15:10:00.
- Validation cutoffs 2016-04-16 15:20:00 to 2016-05-07 04:20:00; 2,959 rows; last target 2016-05-07 04:30:00.
- Test cutoffs 2016-05-07 04:40:00 to 2016-05-27 17:50:00; 2,960 rows; last target 2016-05-27 18:00:00.
- Exclusive boundaries: 2016-04-16 15:20:00 and 2016-05-07 04:40:00. All lag, rolling, target-time and boundary assertions passed.

## Leakage prevention and limitations
The chronological boundaries were fixed before training-only plots and autocorrelation. Boundary-crossing labels are excluded; later cutoffs may use earlier available history. No preprocessing or model was fitted. The CSV has timezone-naive timestamps; availability of the current reading at cutoff remains an assumption. Some weather measurements are interpolated. This single historical household does not establish generalizable performance or clinical migraine forecasting.
