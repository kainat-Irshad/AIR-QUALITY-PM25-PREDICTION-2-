# Exploratory Data Analysis: PM2.5 in Five Pakistani Cities

## 1. Dataset

- Source: Open-Meteo Air Quality API (CAMS model data)
- Cities: Lahore, Islamabad, Rawalpindi, Sialkot, Karachi
- Period: 5 August 2022 to 8 December 2026, hourly
- Final rows: 190,339
- Target: `target_pm2_5_next_1h`

## 2. Data quality

- Duplicate rows: 0. Missing timestamps: 0. Rows rejected by schema validation: 0.
- 144 negative pollutant values were set to missing.
- Lahore and Sialkot values for 14 and 15 December 2022 were set to missing (96 rows), because PM2.5 dropped suddenly to near zero, which looks like a source error.
- Ozone is missing in 0.07% of rows; other pollutants round to 0.00%.
- PM2.5 outliers (IQR rule) were flagged but kept, because pollution spikes can be real: Karachi 2,529, Lahore 2,350, Sialkot 2,139, Islamabad 1,339, Rawalpindi 1,339.

## 3. City comparison

![Average PM2.5](figures/city_average.png)

Lahore has the highest average PM2.5 (about 71 µg/m³), followed by Sialkot (about 62). Islamabad and Rawalpindi are about 39, and Karachi is lowest at about 30.

## 4. Distribution

![Distribution](figures/distribution.png)

PM2.5 is strongly right-skewed. Most hours are roughly between 15 and 60 µg/m³, with a long tail of rare, very high values above 200.

## 5. Daily trend

![Daily trend](figures/daily_trend.png)

Pollution rises every winter, most sharply in Lahore and Sialkot, and falls in spring.

## 6. Monthly pattern

![By month](figures/by_month.png)

January is the worst month (Lahore about 140, Sialkot about 124). April is the cleanest month for most cities, while Karachi is lowest around May.

## 7. Hourly pattern

![By hour](figures/by_hour.png)

Lahore, Sialkot, Islamabad and Rawalpindi are higher at night, with a smaller morning rise. Lahore and Sialkot are lowest around 3 pm. Karachi changes very little during the day.

## 8. Correlation

![Correlation](figures/correlation.png)

- Next-hour PM2.5 is very strongly related to current PM2.5, and also to previous-hour PM2.5.
- PM10 has a strong positive relationship.
- Carbon monoxide, nitrogen dioxide and sulphur dioxide have moderate positive relationships.
- Ozone has a weak negative relationship with PM2.5.

## 9. Limitations

- The data are model estimates, not ground sensor readings.
- Islamabad and Rawalpindi show matching averages, patterns and outlier counts, probably because both fall in the same model grid cell. They should not be treated as independent locations.
- The period does not contain a full number of years, so months are not equally represented.

## 10. Recommendations for modelling

- Split train and test data by timestamp, not randomly.
- Compare every model with a simple baseline: next-hour PM2.5 equals current PM2.5.
- Use city, month and hour as features, since patterns differ between them.
- Do not use `pm2_5_outlier` as a feature, because it was calculated from the whole dataset.
