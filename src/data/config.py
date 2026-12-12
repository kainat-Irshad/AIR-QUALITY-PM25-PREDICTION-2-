from datetime import date, timedelta

# Apni project wali 5 cities yahan likhein: (latitude, longitude)
CITIES = {
    "Lahore": (31.5204, 74.3587),
    "Islamabad": (33.6844, 73.0479),
    "Rawalpindi": (33.5651, 73.0169),
    "Sialkot": (32.4945, 74.5229),
    "Karachi": (24.8607, 67.0011),
}

START_DATE = "2022-08-05"  # global CAMS data August 2022 se hai
END_DATE = (date.today() - timedelta(days=2)).isoformat()

POLLUTANTS = ["pm2_5", "pm10", "carbon_monoxide", "nitrogen_dioxide",
              "sulphur_dioxide", "ozone"]
