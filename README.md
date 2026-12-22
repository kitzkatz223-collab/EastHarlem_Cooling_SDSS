# East Harlem Cooling Center Spatial Decision Support System (SDSS)

## Project Overview

This project encompasses a Spatial Decision Support System (SDSS) that helps identify potential priority areas for cooling center placement in East Harlem, New York City.

The system evaluates where cooling centers may provide the greatest benefit by considering neighborhood heat vulnerability and proximity to existing cooling centers. It is designed to support planning discussions among residents, community organizations, property owners, and emergency management stakeholders.

## Project Objectives

- Identify areas with relatively high heat vulnerability.
- Identify areas with limited proximity to existing cooling centers.
- Combine these criteria into a weighted spatial priority score.
- Allow users to adjust criterion weights and compare alternative planning scenarios.
- Provide an interactive public-facing interface for exploring results.

## Stakeholders

The project considers the perspectives of:

- **East Harlem residents:** Access to cooling resources and equitable distribution of services.
- **WE ACT for Environmental Justice:** Environmental justice and community health priorities.
- **NYC Emergency Management:** Emergency preparedness, coordination, and operational feasibility.
- **Local landlords and property owners:** Space availability, building operations, and concerns about designating properties as cooling locations.

These perspectives inform the decision-making framework; the scenarios are illustrative and do not represent completed stakeholder consultations.

## Methodology

The current model uses two criteria:

### 1. Heat Vulnerability

A heat vulnerability index is used to represent relative heat vulnerability across census tracts. Values are normalized within the study area to a 0–1 scale.

### 2. Existing Cooling Center Access

A binary proximity indicator identifies whether a census tract centroid falls outside the quarter-mile Euclidean buffers around inventoried cooling centers.

A value of 1 indicates the centroid is outside all buffers; 0 indicates it falls within at least one buffer.

### Weighted Priority Score

The model calculates:

`Priority Score
