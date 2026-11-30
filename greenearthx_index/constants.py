"""Fixed parameters of the GreenEarthX index.

Every number here is either published (CEPCI history) or frozen at the value in
the reference paper. Nothing in this module is fitted at run time, so a rebuild
of the same data vintage reproduces the same series exactly.
"""

# --- CEPCI 2002 sub-index weights (Vatavuk, Chem. Eng., Jan 2002, pp. 62-70) --
# Raw shares, total 0.999 because the published table rounds.
CEPCI_2002_CATEGORIES = {
    "heat exchangers and tanks": 0.171,
    "process machinery": 0.065,
    "pipes, valves, fittings": 0.096,
    "process instruments": 0.053,
    "pumps and compressors": 0.032,
    "electrical equipment": 0.035,
    "structural supports and misc.": 0.053,
    "construction labour": 0.290,
    "engineering and supervision": 0.158,
    "buildings": 0.046,
}

# The same shares aggregated into CEPCI's four published sub-indices.
CEPCI_SUB_INDICES = {
    "equipment": 0.505,
    "construction labour": 0.290,
    "engineering and supervision": 0.158,
    "buildings": 0.046,
}

# Mapping from CEPCI categories to the factor series this index actually uses.
SUB_INDEX_WEIGHTS = {
    "steel": {
        "weight": 0.3203,
        "categories": [
            "heat exchangers and tanks",
            "pipes, valves, fittings",
            "structural supports and misc.",
        ],
        "series_id": "WPU1017",
        "title": "PPI, steel mill products",
        "provider": "BLS",
    },
    "machinery": {
        "weight": 0.1502,
        "categories": [
            "process machinery",
            "pumps and compressors",
            "process instruments",
        ],
        "series_id": "WPU11",
        "title": "PPI, machinery",
        "provider": "BLS",
    },
    "electrical": {
        "weight": 0.0350,
        "categories": ["electrical equipment"],
        "series_id": "WPU117",
        "title": "PPI, electrical equipment",
        "provider": "BLS",
    },
    "labour": {
        "weight": 0.2903,
        "categories": ["construction labour"],
        "series_id": "CES2000000008",
        "title": "Average hourly earnings, construction",
        "provider": "BLS",
    },
    "engineering": {
        "weight": 0.1582,
        "categories": ["engineering and supervision"],
        "series_id": "PCU541330541330",
        "title": "PPI, engineering services",
        "provider": "BLS",
    },
    "buildings": {
        "weight": 0.0460,
        "categories": ["buildings"],
        "series_id": "WPUSI012011",
        "title": "PPI, construction materials",
        "provider": "BLS",
    },
}

WEIGHTS = {name: spec["weight"] for name, spec in SUB_INDEX_WEIGHTS.items()}
FACTORS = list(WEIGHTS)

# Cycle factor: Brent spot, one-year lag.
CYCLE = "brent"
CYCLE_LAG = 1
CYCLE_TITLE = "Europe Brent spot price FOB, USD/bbl"
CYCLE_PROVIDER = "EIA"
CYCLE_SOURCE = "https://www.eia.gov/dnav/pet/hist/RBRTEd.htm"

# --- Model constants (frozen, from the reference paper) ---------------------
BETA = 0.0961                    # cycle coefficient, paper section 3.3
CALIBRATION = list(range(2013, 2025))
BASE_YEAR = 2013                 # calibration baseline only, not part of the definition

# --- Join with published CEPCI --------------------------------------------
ANCHOR_YEAR = 2024               # last year with an open CEPCI value
ANCHOR_VALUE = 800.0
HORIZON = 2035                   # last projected year

# --- Published CEPCI, 1990-2024 -------------------------------------------
# Source: the University of Manchester GCED open table (accessed 7 April 2026).
# The publisher stopped printing the index in September 2024, so 2024 is the
# last year with an open value.
CEPCI_PUBLISHED = {
    1990: 357.6, 1991: 361.3, 1992: 358.2, 1993: 359.2, 1994: 368.1,
    1995: 381.1, 1996: 381.7, 1997: 386.5, 1998: 389.5, 1999: 390.6,
    2000: 394.1, 2001: 394.3, 2002: 395.6, 2003: 402.0, 2004: 444.2,
    2005: 468.2, 2006: 499.6, 2007: 525.4, 2008: 575.4, 2009: 521.9,
    2010: 550.8, 2011: 585.7, 2012: 584.6, 2013: 567.3, 2014: 576.1,
    2015: 556.8, 2016: 541.7, 2017: 567.5, 2018: 603.1, 2019: 607.5,
    2020: 596.2, 2021: 708.8, 2022: 816.0, 2023: 797.9, 2024: 800.0,
}

# Reference values that are published but not part of the open table.
# 2025: annual average +1.6% on 2024, stated in the free abstract of the annual
# article (Chemical Engineering, 2 April 2026). The level 812.8 is arithmetic.
CEPCI_REFERENCE = {
    2025: {
        "value": 812.8,
        "basis": "800.0 x 1.016",
        "source": "https://www.chemengonline.com/inflationary-pressures-push-2025-cepci-annual-average-higher-than-2024",
        "status": "derived from the published +1.6%, not a printed level",
    }
}

# --- Forward-projection rule ---------------------------------------------
TREND_WINDOW = 10                # years used for the basket trend
BAND_GROWTH_STEP = 0.02          # +/- points on the basket growth
BAND_GROWTH_CAP = 0.06           # highest growth the high case may use
BAND_FUEL_LOW = 0.75             # fuel multiplier, low case
BAND_FUEL_HIGH = 1.25            # fuel multiplier, high case

# --- Location factors ------------------------------------------------------
# Relative capital construction cost by location, expressed on a US Gulf Coast
# basis (the same basis as this index). A local cost is the escalated US cost
# multiplied by the factor for the target location.
#
# Source: Towler, G., & Sinnott, R. (2022). Chemical Engineering Design
# (3rd ed.). Butterworth-Heinemann, Table 7.7, "Location factors".
# These are indicative relative values; they move with currency exchange rates
# and local practice, and should be replaced by project-specific data where it
# exists. See sources/location-factors.md for the caveats.
LOCATION_FACTOR_BASIS = "US Gulf Coast"
LOCATION_FACTOR_SOURCE = (
    "Towler, G., & Sinnott, R. (2022). Chemical Engineering Design, "
    "3rd ed., Table 7.7"
)
LOCATION_FACTORS: list[dict] = [
    {"location": "US Gulf Coast", "region": "United States", "factor": 1.00},
    {"location": "US Midwest", "region": "United States", "factor": 1.02},
    {"location": "US East Coast", "region": "United States", "factor": 1.04},
    {"location": "US West Coast", "region": "United States", "factor": 1.07},
    {"location": "Canada (Ontario)", "region": "Canada", "factor": 1.00},
    {"location": "Canada (Fort McMurray)", "region": "Canada", "factor": 1.60},
    {"location": "Mexico", "region": "Latin America", "factor": 1.03},
    {"location": "Brazil", "region": "Latin America", "factor": 1.14},
    {"location": "United Kingdom", "region": "Europe", "factor": 1.02},
    {"location": "Germany", "region": "Europe", "factor": 1.11},
    {"location": "France", "region": "Europe", "factor": 1.13},
    {"location": "Italy", "region": "Europe", "factor": 1.14},
    {"location": "Netherlands", "region": "Europe", "factor": 1.19},
    {"location": "Russia", "region": "Europe", "factor": 1.53},
    {"location": "Middle East", "region": "Middle East", "factor": 1.07},
    {"location": "India", "region": "Asia Pacific", "factor": 1.02},
    {"location": "Southeast Asia", "region": "Asia Pacific", "factor": 1.12},
    {"location": "China (imported)", "region": "Asia Pacific", "factor": 1.12},
    {"location": "China (indigenous)", "region": "Asia Pacific", "factor": 0.61},
    {"location": "Japan", "region": "Asia Pacific", "factor": 1.26},
    {"location": "Australia", "region": "Asia Pacific", "factor": 1.21},
]
