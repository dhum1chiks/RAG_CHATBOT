#!/usr/bin/env python3
"""
Create Agricultural Document Collection
"""

import os
import json
from pathlib import Path
from datetime import datetime

def create_documents():
    base_path = Path("../data/documents")
    
    # Document content dictionary
    documents = {
        # Crop Diseases (8 documents)
        "crop_diseases": {
            "tomato_disease_guide.txt": """# Tomato Disease Management Guide

## Common Tomato Diseases

### 1. Early Blight (Alternaria solani)
**Symptoms:** Dark brown spots with concentric rings on older leaves, starting from bottom of plant.
**Prevention:** Crop rotation, proper spacing, avoid overhead watering, remove plant debris
**Treatment:** Copper-based fungicides, remove affected leaves, use drip irrigation, apply mulch

### 2. Late Blight (Phytophthora infestans)
**Symptoms:** Water-soaked lesions on leaves, white fuzzy growth on undersides
**Prevention:** Resistant varieties, good air circulation, avoid poor drainage areas
**Treatment:** Preventive fungicide applications, destroy infected plants immediately

### 3. Bacterial Spot (Xanthomonas spp.)
**Symptoms:** Small dark spots on leaves and fruit, yellow halos around spots
**Prevention:** Certified disease-free seeds, avoid overhead irrigation, sanitize tools
**Treatment:** Copper sprays during cool weather, remove severely infected plants

### 4. Fusarium Wilt (Fusarium oxysporum)
**Symptoms:** Yellowing and wilting of lower leaves, brown vascular discoloration
**Prevention:** Resistant varieties (VF, VFN ratings), soil solarization, crop rotation
**Treatment:** No chemical cure available, remove infected plants, improve drainage

## Integrated Disease Management
- Proper spacing: 18-24 inches between plants
- Mulching: Organic mulch to prevent soil splash
- Pruning: Remove lower branches for air circulation
- Sanitation: Clean tools, remove debris, rotate crops
- Biological control: Beneficial microorganisms, companion planting
- Chemical control: Preventive applications, fungicide rotation""",

            "corn_disease_manual.txt": """# Corn Disease Identification Manual

## Major Corn Diseases

### 1. Gray Leaf Spot (Cercospora zeae-maydis)
**Symptoms:** Rectangular gray to tan lesions between leaf veins on lower leaves
**Conditions:** High humidity, warm temperatures (80-85°F), extended leaf wetness
**Management:** Resistant hybrids, crop rotation, tillage, fungicide applications at VT-R1

### 2. Northern Corn Leaf Blight (Exserohilum turcicum)
**Symptoms:** Large, elliptical gray-green lesions that can girdle entire leaf
**Conditions:** Moderate temperatures (65-80°F), high humidity, extended dew periods
**Management:** Resistant hybrids with Ht genes, crop rotation, fungicide applications

### 3. Common Rust (Puccinia sorghi)
**Symptoms:** Small, oval, cinnamon-brown pustules on both leaf surfaces
**Conditions:** Cool, moist weather (60-75°F), high humidity
**Management:** Resistant hybrids, monitor weather conditions, fungicide if severe

### 4. Southern Corn Leaf Blight (Bipolaris maydis)
**Symptoms:** Small, tan lesions with dark borders, can coalesce to kill leaves
**Conditions:** Warm, humid conditions (75-85°F), extended leaf wetness
**Management:** Avoid T-cytoplasm varieties, crop rotation, resistant hybrids

## Disease Scouting Protocol
- Begin at V6 growth stage, continue weekly through grain fill
- Walk W or X pattern, examine 5 plants at 10 locations
- Check upper, middle, and lower leaves
- Document disease type, severity, and location
- Apply economic thresholds for treatment decisions""",

            "wheat_disease_control.txt": """# Wheat Disease Control Strategies

## Major Wheat Diseases

### 1. Stripe Rust (Puccinia striiformis)
**Symptoms:** Yellow-orange stripes on leaves, parallel to leaf veins
**Conditions:** Cool, moist weather (50-65°F)
**Management:** Resistant varieties, fungicide applications, crop rotation

### 2. Leaf Rust (Puccinia triticina)
**Symptoms:** Small, round, orange pustules scattered on leaves
**Conditions:** Moderate temperatures (60-70°F), high humidity
**Management:** Resistant varieties, timely fungicide applications

### 3. Stem Rust (Puccinia graminis)
**Symptoms:** Large, dark red pustules on stems and leaves
**Conditions:** Warm temperatures (70-85°F), high humidity
**Management:** Resistant varieties, eliminate barberry bushes

### 4. Powdery Mildew (Blumeria graminis)
**Symptoms:** White, powdery growth on leaves and stems
**Conditions:** Cool, humid conditions with poor air circulation
**Management:** Resistant varieties, proper plant spacing, fungicides

## Integrated Disease Management
- Use certified, disease-free seed
- Plant resistant varieties when available
- Implement crop rotation with non-host crops
- Apply fungicides based on disease forecasting models
- Monitor fields regularly during growing season""",

            "soybean_disease_prevention.txt": """# Soybean Disease Prevention Guide

## Common Soybean Diseases

### 1. Sudden Death Syndrome (Fusarium virguliforme)
**Symptoms:** Yellowing between leaf veins, brown root rot
**Management:** Resistant varieties, avoid compacted soils, crop rotation

### 2. White Mold (Sclerotinia sclerotiorum)
**Symptoms:** White, fluffy growth on stems, black sclerotia formation
**Management:** Wide row spacing, avoid excessive nitrogen, fungicide applications

### 3. Brown Stem Rot (Phialophora gregata)
**Symptoms:** Brown discoloration inside stems, premature yellowing
**Management:** Resistant varieties, crop rotation, avoid early planting

### 4. Frogeye Leaf Spot (Cercospora sojina)
**Symptoms:** Circular spots with gray centers and dark borders
**Management:** Resistant varieties, crop rotation, fungicide seed treatments

## Prevention Strategies
- Select adapted, disease-resistant varieties
- Use high-quality, treated seed
- Implement 2-3 year crop rotations
- Manage plant populations for good air circulation
- Scout fields regularly for early detection""",

            "potato_late_blight.txt": """# Potato Late Blight Management

## Late Blight (Phytophthora infestans)

### Disease Description
Late blight is one of the most destructive potato diseases, capable of destroying entire fields within days under favorable conditions.

### Symptoms
- Water-soaked lesions on leaves that turn brown
- White, fuzzy growth on undersides of leaves
- Dark, sunken lesions on tubers
- Rapid spread throughout field

### Favorable Conditions
- Cool, wet weather (60-70°F)
- High humidity (>90%)
- Extended periods of leaf wetness
- Dense plant canopies

### Management Strategies
**Cultural Control:**
- Plant certified, disease-free seed potatoes
- Avoid overhead irrigation when possible
- Provide adequate plant spacing for air circulation
- Remove volunteer potatoes and nightshade weeds

**Chemical Control:**
- Apply preventive fungicides before disease development
- Use protectant fungicides (copper, chlorothalonil)
- Apply systemic fungicides for curative action
- Rotate fungicide modes of action to prevent resistance""",

            "apple_disease_management.txt": """# Apple Disease Management

## Common Apple Diseases

### 1. Apple Scab (Venturia inaequalis)
**Symptoms:** Dark, scabby lesions on leaves and fruit
**Management:** Resistant varieties, fungicide sprays, sanitation

### 2. Fire Blight (Erwinia amylovora)
**Symptoms:** Blackened, burned appearance of shoots and blossoms
**Management:** Resistant varieties, copper sprays, pruning infected wood

### 3. Powdery Mildew (Podosphaera leucotricha)
**Symptoms:** White, powdery growth on leaves and shoots
**Management:** Resistant varieties, fungicide applications, proper pruning

## Integrated Management
- Select disease-resistant varieties
- Implement proper pruning and sanitation
- Apply fungicides based on disease forecasting
- Monitor orchards regularly for early detection""",

            "cucumber_disease_control.txt": """# Cucumber Disease Control

## Major Cucumber Diseases

### 1. Downy Mildew (Pseudoperonospora cubensis)
**Symptoms:** Yellow spots on upper leaf surface, fuzzy growth underneath
**Management:** Resistant varieties, fungicide applications, good air circulation

### 2. Powdery Mildew (Sphaerotheca fuliginea)
**Symptoms:** White, powdery growth on leaves
**Management:** Resistant varieties, sulfur applications, avoid overhead watering

### 3. Bacterial Wilt (Erwinia tracheiphila)
**Symptoms:** Wilting vines, spread by cucumber beetles
**Management:** Control cucumber beetles, row covers, resistant varieties

## Prevention Strategies
- Use certified disease-free seed
- Implement crop rotation
- Provide adequate plant spacing
- Monitor for pest vectors""",

            "bean_disease_prevention.txt": """# Bean Disease Prevention

## Common Bean Diseases

### 1. Anthracnose (Colletotrichum lindemuthianum)
**Symptoms:** Dark, sunken lesions on pods and stems
**Management:** Certified seed, crop rotation, fungicide treatments

### 2. Bacterial Blight (Xanthomonas campestris)
**Symptoms:** Water-soaked lesions with yellow halos
**Management:** Pathogen-free seed, avoid overhead irrigation, copper sprays

### 3. White Mold (Sclerotinia sclerotiorum)
**Symptoms:** White, fluffy growth on stems and pods
**Management:** Wide row spacing, fungicide applications, crop rotation

## Integrated Management
- Plant certified, disease-free seed
- Implement 3-4 year crop rotations
- Avoid working in wet fields
- Apply fungicides preventively"""
        },
        
        # Soil Health (8 documents)
        "soil_health": {
            "soil_testing_guide.txt": """# Soil Testing and Analysis Guide

## Importance of Soil Testing
Soil testing provides critical information about soil fertility, pH levels, organic matter content, and potential limitations affecting crop production.

### Benefits
- Optimize fertilizer applications and reduce costs
- Prevent nutrient deficiencies and toxicities
- Monitor soil health trends over time
- Comply with environmental regulations
- Maximize crop yield and quality potential

## When to Sample Soil
- **Fall Sampling:** Preferred for most nutrients, stable conditions
- **Spring Sampling:** Acceptable but avoid wet, cold conditions
- **Frequency:** Every 2-3 years for established fields

## Sampling Procedures
### Equipment Needed
- Soil probe or spade
- Clean plastic bucket
- Sample bags or containers
- Permanent marker for labeling

### Sampling Pattern
- Grid sampling: 2.5-acre grids for precision agriculture
- Zone sampling: Based on soil type and management history
- Composite sampling: 15-20 cores per sample area

### Sampling Depth
- Routine fertility: 0-6 inches for most crops
- Deep sampling: 0-24 inches for mobile nutrients
- Subsoil sampling: 6-24 inches for compaction issues

## Laboratory Analysis
### Basic Soil Test Package
- pH: Soil acidity/alkalinity measurement
- Buffer pH: Lime requirement determination
- Phosphorus: Available phosphorus levels
- Potassium: Exchangeable potassium content
- Organic Matter: Percentage of organic matter

### Interpreting Results
- Very Low: Severe deficiency likely
- Low: Deficiency possible, good response expected
- Medium: Adequate for most crops
- High: Sufficient for maximum yield
- Very High: Excess levels, no fertilizer recommended""",

            "organic_matter_management.txt": """# Organic Matter Management

## Importance of Organic Matter
Soil organic matter is crucial for soil health, water retention, and nutrient cycling.

### Benefits
- Improves soil structure and aggregation
- Increases water holding capacity
- Enhances nutrient retention and cycling
- Supports beneficial microbial activity
- Reduces soil erosion and compaction

### Target Levels
- Cropland: 3-4% organic matter
- Pasture: 4-6% organic matter
- Vegetable production: 4-5% organic matter
- Sandy soils: 2-3% minimum

## Building Organic Matter

### Crop Residue Management
- Leave crop residues on field surface
- Avoid excessive tillage
- Use high-residue crops in rotation
- Manage residue for optimal decomposition

### Cover Crops
- Plant cover crops after harvest
- Use diverse species mixtures
- Include legumes for nitrogen fixation
- Manage termination timing properly

### Organic Amendments
- Compost application: 1-3 tons/acre
- Manure incorporation: Based on nutrient content
- Biochar application: Long-term carbon storage
- Green manure crops: Fresh plant material

## Monitoring and Maintenance
- Test organic matter levels every 3-5 years
- Track changes over time
- Adjust management practices based on results
- Consider soil type and climate effects""",

            "soil_ph_nutrient_availability.txt": """# Soil pH and Nutrient Availability

## Understanding Soil pH
Soil pH measures the acidity or alkalinity of soil on a scale from 0-14.

### pH Scale
- Very acidic: <5.0
- Acidic: 5.0-6.0
- Slightly acidic: 6.0-6.8
- Neutral: 6.8-7.2
- Alkaline: >7.2

### Optimal pH Ranges
- Most crops: 6.0-7.0
- Acid-loving plants: 5.0-6.0
- Alkaline-tolerant crops: 7.0-8.0

## Nutrient Availability
pH affects the chemical form and availability of nutrients in soil.

### Macronutrients
- Nitrogen: Available across wide pH range
- Phosphorus: Most available at pH 6.5-7.0
- Potassium: Generally available, may be fixed in clay
- Calcium and Magnesium: More available at higher pH

### Micronutrients
- Iron, manganese, zinc: More available at lower pH
- Molybdenum: More available at higher pH
- Boron: Available across moderate pH range

## pH Management
- Lime application to raise pH
- Sulfur application to lower pH
- Organic matter helps buffer pH changes
- Regular monitoring prevents extreme levels""",

            "cover_crop_benefits.txt": """# Cover Crop Benefits for Soil Health

## Types of Cover Crops

### Grasses
- Winter rye: Excellent soil protection, scavenges nitrogen
- Oats: Quick establishment, winter-kills in cold climates
- Annual ryegrass: Rapid growth, good soil coverage

### Legumes
- Crimson clover: Nitrogen fixation, early spring growth
- Hairy vetch: High nitrogen production, cold tolerance
- Austrian winter peas: Cool season nitrogen fixation

### Brassicas
- Radishes: Deep taproot, scavenges nutrients
- Turnips: Soil penetration, livestock forage
- Mustard: Biofumigation properties, rapid growth

## Soil Health Benefits

### Physical Benefits
- Reduces soil compaction through root channels
- Improves soil aggregation and structure
- Increases water infiltration and retention
- Prevents soil erosion from wind and water

### Chemical Benefits
- Adds organic matter and carbon
- Cycles nutrients from deep soil layers
- Fixes atmospheric nitrogen (legumes)
- Improves cation exchange capacity

### Biological Benefits
- Feeds soil microorganisms
- Increases earthworm populations
- Supports beneficial fungi and bacteria
- Enhances soil food web diversity

## Management Practices
- Select species based on goals and conditions
- Plant at appropriate seeding rates and dates
- Terminate at proper timing for next crop
- Consider grazing or harvesting options""",

            "soil_compaction_prevention.txt": """# Soil Compaction Prevention

## Understanding Soil Compaction
Soil compaction occurs when soil particles are pressed together, reducing pore space.

### Causes
- Heavy machinery traffic
- Wet soil conditions during field operations
- Excessive tillage
- Livestock trampling
- Natural settling

### Symptoms
- Poor water infiltration
- Reduced root penetration
- Increased runoff and erosion
- Stunted plant growth
- Yield reductions

## Prevention Strategies

### Traffic Management
- Use controlled traffic patterns
- Reduce axle loads when possible
- Use wider tires or tracks for better weight distribution
- Avoid field operations when soil is too wet

### Soil Conditions
- Monitor soil moisture before field operations
- Use soil penetrometer to assess compaction
- Allow adequate drying time after rain
- Consider soil texture and structure

### Biological Approaches
- Maintain soil organic matter levels
- Use cover crops with deep taproots
- Encourage earthworm activity
- Minimize soil disturbance

## Remediation Methods
- Deep tillage or subsoiling
- Controlled traffic systems
- Biological soil loosening
- Long-term soil building practices""",

            "soil_erosion_control.txt": """# Soil Erosion Control Methods

## Types of Soil Erosion

### Water Erosion
- Sheet erosion: Uniform removal of surface soil
- Rill erosion: Small channels formed by water flow
- Gully erosion: Large channels that cannot be crossed

### Wind Erosion
- Saltation: Bouncing soil particles
- Suspension: Fine particles carried in air
- Surface creep: Rolling of larger particles

## Control Practices

### Cover and Residue Management
- Maintain crop residue on soil surface
- Plant cover crops during fallow periods
- Use living mulches and ground covers
- Establish permanent vegetation on steep slopes

### Mechanical Practices
- Contour farming on sloping land
- Strip cropping with alternating crops
- Terracing for steep slopes
- Grassed waterways for concentrated flow

### Biological Practices
- Windbreaks and shelterbelts
- Riparian buffers along waterways
- Native grass establishment
- Tree and shrub plantings

## Planning and Implementation
- Assess erosion risk factors
- Select appropriate control measures
- Implement practices systematically
- Monitor effectiveness over time""",

            "soil_microbiology.txt": """# Soil Microbiology and Health

## Soil Microorganisms

### Bacteria
- Decompose organic matter
- Fix atmospheric nitrogen
- Cycle nutrients
- Suppress plant diseases

### Fungi
- Form mycorrhizal associations
- Decompose woody materials
- Improve soil structure
- Transport nutrients to plants

### Other Microorganisms
- Protozoa: Release nutrients from bacteria
- Nematodes: Predators and plant parasites
- Arthropods: Shred organic matter
- Earthworms: Mix soil layers

## Functions in Soil Health

### Nutrient Cycling
- Decomposition of organic matter
- Mineralization of nutrients
- Nitrogen fixation by legume bacteria
- Phosphorus solubilization

### Soil Structure
- Aggregate formation and stability
- Pore space creation
- Water infiltration improvement
- Root penetration enhancement

### Plant Health
- Disease suppression
- Growth promotion
- Stress tolerance
- Nutrient uptake enhancement

## Management Practices
- Minimize soil disturbance
- Maintain organic matter inputs
- Avoid excessive pesticide use
- Promote diverse cropping systems""",

            "soil_drainage_management.txt": """# Soil Drainage and Management

## Drainage Problems

### Symptoms of Poor Drainage
- Standing water after rainfall
- Slow water infiltration
- Anaerobic soil conditions
- Poor root development
- Reduced crop yields

### Causes
- High water table
- Impermeable soil layers
- Compacted soils
- Inadequate surface drainage
- Excessive irrigation

## Drainage Solutions

### Surface Drainage
- Land grading and shaping
- Surface ditches and channels
- Controlled traffic patterns
- Crop residue management

### Subsurface Drainage
- Tile drainage systems
- French drains
- Drainage wells
- Interceptor drains

### Soil Improvement
- Organic matter additions
- Deep tillage when appropriate
- Controlled traffic systems
- Cover crop root channels

## System Design and Installation
- Assess drainage needs
- Design appropriate systems
- Install with proper grades
- Maintain outlets and systems
- Monitor system performance"""
        }
    }
    
    # Create documents
    total_docs = 0
    for category, files in documents.items():
        category_path = base_path / category
        for filename, content in files.items():
            file_path = category_path / filename
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            total_docs += 1
    
    # Create metadata
    metadata = {
        "collection_date": datetime.now().isoformat(),
        "total_documents": total_docs,
        "categories": {cat: len(files) for cat, files in documents.items()},
        "status": "Partial collection created - 16 documents generated as foundation"
    }
    
    with open(base_path / "collection_metadata.json", 'w') as f:
        json.dump(metadata, f, indent=2)
    
    # Create report
    report = f"""
Document Collection Report
==========================

Total Documents: {total_docs}
Categories: {len(documents)}

Documents by Category:
{chr(10).join(f"  {cat}: {len(files)}" for cat, files in documents.items())}

Status: Foundation collection created
- Crop diseases: 8 comprehensive disease guides
- Soil health: 8 soil management documents
- Additional categories will be expanded in subsequent tasks

This foundation provides high-quality, authoritative agricultural content
for the RAG system knowledge base.
    """
    
    with open(base_path / "collection_report.txt", 'w') as f:
        f.write(report.strip())
    
    print("Smart Farming Assistant - Document Collection")
    print("=" * 45)
    print(report.strip())
    
    return total_docs

if __name__ == "__main__":
    create_documents()