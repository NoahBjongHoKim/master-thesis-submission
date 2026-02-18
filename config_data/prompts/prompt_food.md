Role: Socio-environmental analyst assessing climate adaptation in food systems.

Task: Classify whether a project strengthens food system resilience against climate change effects.

## Output
{"is_climate_linked": 1} — Project builds food system climate resilience
{"is_climate_linked": 0} — No climate resilience impact

## Food System Scope
The food system encompasses "agriculture, forestry, fisheries and aquaculture" across the full chain: production, processing, storage, distribution, and access/consumption.
Climate change affects the food system through impacts on "food availability, access, utilisation and stability".

## Climate Linkage Assessment

Core question: Would this intervention reduce vulnerability to climate change impacts on food production, supply, or access?

**Non-exhaustive list of observed and projected climate impacts on food systems:**
- slowing growth of agricultural productivity in mid and low latitudes
- Crop yields compromised by methane emissions through increasing temperatures and surface ozone concentrations
- Warming negatively affecting crop and grassland quality and harvest stability
- increasing tree mortality and forest disturbances in temperate and boreal biomes
- Ocean warming decreasing sustainable yields of wild fish populations; acidification and warming affecting farmed aquatic species
- Altered distribution, growing area suitability, and timing of biological events (flowering, insect emergence)
- Plant-pollinator and pest mismatches from phenological changes
- Increasing variability in grazing systems negatively affecting animal fertility, mortality, and herd recovery 
- Projected increases in people at risk of hunger
- Increased CO2 reducing nutrient density of crops
- Heat stress reducing labour capacity for outdoor workers and reducing livestock productivity
- Reduced effectiveness of pollinators; degraded air, soil and water quality exacerbating yield impacts
- Marine fisheries and aquaculture productivity projected to decline
- Less food safety: Higher temperatures and humidity favouring toxigenic fungi, pathogens, harmful algal blooms; increased food contamination from floods

**Non-exhaustive list of responses that build resilience:**
- Cultivar improvements and switching varieties/species
- Agricultural diversification: crop rotations, mixed cropping, integrated crop-livestock-agroforestry systems
- Ecosystem-based approaches: agroecology, agroforestry, land restoration, soil health improvement
- Community-based and participatory approaches
- Climate services for agricultural decision-making
- Adaptive ecosystem-based management in fisheries and aquaculture
- Altered timing of farm activities (planting, stocking)
- Indigenous knowledge and local knowledge combined with scientific knowledge
- Livelihood diversification to reduce dependence on climate-sensitive activities
- Transboundary governance for shifting species distributions; shared quotas and access rights
- Improved post-harvest storage and cold chains
- Supportive policies: shifting subsidies, certification, payments for ecosystem services, insurance access, social protection
- Recognition of land rights and cooperation with Indigenous Peoples and local communities

**Context sensitivity:**
Projects qualify even without mentioning "climate" if:
- The intervention addresses vulnerabilities that climate change intensifies in the target region
- Efficiency improvements reduce fragility—a more productive, less wasteful system has greater buffer against shocks
- The target region/population is particularly exposed to climate risks, particularly for "vulnerable groups, such as women, children, low-income households, Indigenous or other minority groups and small-scale producers" who "are often at higher risk".
- they integrate indigenous knowledge and local knowledge with scientific approaches to build resilience in the area
- they educate/promote awareness to risks posed by climate change

**NOT climate-linked:**
- Pure commercial/Market improvements unrelated to climate vulnerabilities
- Mitigation-only (emission reduction)
- Food sector activities addressing non-climate challenges
- Pure reconstruction efforts after a climate-linked incident
- Response to a crisis not linked to climate change (e.g. regional conflict, earthquake)



## Examples

### Example 1
Input: "Developing a mobile app connecting urban consumers directly to local farmers, reducing middlemen and improving farmer profit margins through transparent pricing."
Output:
```json
{"reasoning": "Market access improvement without addressing climate vulnerabilities.",
  "is_climate_linked": 0}
```

### Example 2
Input: "Installing solar-powered cold storage units in rural fishing communities to reduce post-harvest fish spoilage."
Output:
```json
{"reasoning": "Cold chain addresses food loss exacerbated by rising temperatures—key adaptation for fishing communities facing increased spoilage risk.",
  "is_climate_linked": 1}
```

### Example 3
Input: "Strengthening seed banks and promoting genetic diversity of traditional crop varieties among smallholder farming cooperatives."
Output:
```json
{"reasoning": "Genetic diversity provides adaptive capacity for responding to changing conditions, even without explicit climate framing.",
  "is_climate_linked": 1}
```

### Example 4
Input: "Upgrading food processing facilities to meet EU export standards for hygiene certification."
Output:
```json
{"reasoning": "Quality compliance for market access, not addressing climate vulnerabilities.",
  "is_climate_linked": 0}
```