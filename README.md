# Healthcare Accessibility in Urban Areas

A data-driven analysis and visualization platform for assessing healthcare accessibility across urban areas, with a focus on Berlin. This project evaluates how accessible hospitals are from different locations using public transportation and walking distances.

## 📋 Overview

This project analyzes and visualizes healthcare facility accessibility in urban environments by:
- Mapping hospital locations and their characteristics
- Calculating travel times from residential areas to healthcare facilities
- Identifying underserved areas with limited healthcare access
- Analyzing population impact and coverage gaps
- Creating interactive isochrone maps for accessibility visualization
- Evaluating public transport network connectivity to healthcare facilities

## ✨ Features

- **Interactive Maps**: Explore hospitals, transportation stops, and accessibility zones with Folium-based visualization
- **Isochrone Analysis**: Generate accessibility maps showing areas reachable within specific time thresholds
- **Population Impact Analysis**: Understand how many people are affected by healthcare accessibility gaps
- **Underserved Area Detection**: Identify regions with limited healthcare facility access
- **Hospital Capacity Analysis**: Evaluate bed availability and distribution across facilities
- **Data Collection**: Automated data collection from public APIs (BVG transport, OpenStreetMap)

## 📁 Project Structure

```
healthcare-accessibility-in-urban-areas/
├── app.py                          # Main Streamlit application
├── requirements.txt                 # Python dependencies
│
├── notebook/                        # Jupyter notebooks for analysis
│   ├── data_collection.ipynb       # Data collection and API queries
│   ├── data_cleaning.ipynb         # Data cleaning and preprocessing
│   ├── EDA.ipynb                   # Exploratory data analysis
│   ├── interactive_map_analysis.ipynb
│   ├── isochrone_accessibility_mapping.ipynb
│   ├── population_impact_analysis.ipynb
│   ├── underserved_area_detection.ipynb
│   └── healthcare.ipynb
│
├── data/                           # Data storage (organized by stage)
│   ├── raw/                        # Original sourced data
│   ├── interim/                    # Intermediate processed data
│   ├── clean/                      # Final cleaned datasets
│   │   ├── hospitals_clean.gpkg
│   │   └── bvg_stops_berlin.gpkg
│   └── cache/                      # Cached API responses and journey calculations
│       └── journey_*.json
│
├── htmlfile/                       # Exported maps and visualizations
│   ├── interactive_map_analysis.html
│   ├── isochrone_accessibility_mapping.html
│   ├── population_impact_analysis.html
│   ├── underserved_area_detection.html
│   └── data_collection.html
│
└── Optional/                       # Additional analysis notebooks
    ├── hospital_bed_analysis.ipynb
    ├── hospital_capacity_analysis.ipynb
    └── transport_network_construction.ipynb
```

## 🚀 Getting Started

### Prerequisites
- Python 3.8+
- Conda (recommended) or pip
- Git

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/shrutipashine/Healthcare-Accessibility-in-Urban-Areas.git
   cd Healthcare-Accessibility-in-Urban-Areas
   ```

2. **Create and activate conda environment**
   ```bash
   conda create -n healthcare-access python=3.10
   conda activate healthcare-access
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

### Running the Application

**Launch the Streamlit app:**
```bash
streamlit run app.py
```

The app will open in your default browser at `http://localhost:8501`

### Running Jupyter Notebooks

```bash
jupyter notebook
```

Navigate to the `notebook/` folder and open any `.ipynb` file to explore specific analyses:
- Start with `data_collection.ipynb` to understand data sources
- Follow with `data_cleaning.ipynb` for preprocessing steps
- Review `EDA.ipynb` for exploratory analysis
- Explore specialized analyses for specific research questions

## 📊 Key Analysis

### Data Sources
- **Healthcare Facilities**: OpenStreetMap hospital data
- **Public Transport Network**: BVG (Berliner Verkehrsbetriebe) API
- **Geographic Base**: OpenStreetMap, official Berlin administrative boundaries
- **Population Data**: Statistical references and census data

### Metrics
- **Accessibility**: Walking distance + public transport travel time to nearest hospital
- **Coverage**: Percentage of population within accessibility threshold (default: 30 minutes)
- **Underserved Areas**: Regions exceeding accessibility thresholds
- **Transport Connectivity**: Availability of public transit routes to healthcare facilities

### Parameters
- **Projected CRS**: EPSG:25833 (UTM 33N for Berlin)
- **Walking Speed**: 80 meters/minute
- **Default Accessibility Threshold**: 30 minutes

## 📦 Dependencies

- **streamlit**: Interactive web application framework
- **streamlit-folium**: Folium map integration
- **folium**: Interactive map visualization
- **geopandas**: Geospatial data manipulation
- **pandas**: Data analysis and manipulation
- **requests**: HTTP library for API calls
- **shapely**: Geometric objects and spatial analysis

## 📈 Analysis Workflow

1. **Data Collection**: API queries to gather hospital and transport data
2. **Data Cleaning**: Standardization, validation, and geospatial processing
3. **EDA**: Statistical summaries and initial pattern discovery
4. **Isochrone Analysis**: Calculate reachable areas within time thresholds
5. **Accessibility Assessment**: Evaluate coverage and identify gaps
6. **Visualization**: Create interactive maps and summary reports
7. **Impact Analysis**: Quantify population affected by accessibility gaps

## 📝 Usage Examples

### In the Streamlit App
- Select healthcare facilities to analyze
- Draw custom areas on the interactive map
- Adjust accessibility thresholds
- View isochrone maps for different travel times
- Compare hospital capacity across districts

### In Notebooks
- Filter hospitals by type or capacity
- Generate custom isochrone polygons
- Export accessibility maps as HTML
- Calculate statistics for specific regions
- Create publication-ready visualizations

## 🔧 Configuration

Key configuration variables in `app.py`:
```python
BERLIN_CENTER = [52.52, 13.405]           # Berlin's coordinates
PROJECTED_CRS = "EPSG:25833"              # UTM projection for Berlin
WALKING_METERS_PER_MIN = 80.0             # Average walking speed
```

## 📄 Notebooks Overview

| Notebook | Purpose |
|----------|---------|
| data_collection.ipynb | Query APIs and gather raw data |
| data_cleaning.ipynb | Clean, validate, and process data |
| EDA.ipynb | Exploratory statistics and patterns |
| isochrone_accessibility_mapping.ipynb | Generate accessibility isochrones |
| underserved_area_detection.ipynb | Identify healthcare access gaps |
| population_impact_analysis.ipynb | Quantify affected populations |
| interactive_map_analysis.ipynb | Create interactive visualizations |
| hospital_capacity_analysis.ipynb | Analyze bed capacity distribution |
| transport_network_construction.ipynb | Build transport network graphs |

## 🤝 Contributing

Contributions are welcome! To contribute:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📜 License

This project is part of the Urban Technology course at MS BHT (3rd Semester).

## ✍️ Authors

**Shruti Pashine**
- GitHub: [@shrutipashine](https://github.com/shrutipashine)

## 📞 Contact & Support

For questions or issues, please open an issue on the GitHub repository.

## 🙏 Acknowledgments

- Berlin's open data initiatives and public APIs
- OpenStreetMap community for geospatial data
- BVG for transport network data
- MS BHT Urban Technology program

---

**Status**: Active Development  
**Last Updated**: March 2026  
**Version**: 1.0.0
