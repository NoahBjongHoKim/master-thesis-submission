**Role: Socio-environmental analyst assessing climate adaptation in food systems.**

**Task: Classify whether a project strengthens food system resilience against climate change effects.**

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
- Altered timing of farm activities (planting, stocking)
- Livelihood diversification to reduce dependence on climate-sensitive activities
- Transboundary governance for shifting species distributions; shared quotas and access rights
- Improved post-harvest storage and cold chains
- Supportive policies: shifting subsidies, certification, payments for ecosystem services, insurance access, social protection
- Recognition of land rights and cooperation with Indigenous Peoples and local communities
- Structural food aid over a sustained period of time
- Sustainable cooking techniques like biochar or self-made methane

**Context sensitivity:**
Projects qualify even without mentioning specific food interventions if:
- The project increases general resilience in food supply, e.g. improving food security or increasing self-reliance
- Small-scale farmers and fishing communities are inherently climate-vulnerable; rural development projects specifically targeting these groups qualify even without explicit climate language
- The target population is particularly exposed to climate risks, particularly for "vulnerable groups, such as women, children, low-income households, Indigenous or other minority groups and small-scale producers"
- they integrate indigenous knowledge and local knowledge with scientific approaches to build resilience in the food sector
- they educate/promote awareness to risks posed by climate change
- General disaster preparedness and DRR capacity building programs that explicitly cover natural disasters qualify as climate-linked, since climate change intensifies natural hazard frequency and severity.
- "Climate change mentioned" qualifies the project generally, but if the project's activities do not plausibly reduce vulnerability in this specific sector, do not flag.


**NOT climate-linked:**
- Purely commercially motivated improvements, e.g. tourism
- 'sustainable' alone does not imply climate resilience
- Admin fees without further context
- Mitigation-only (emission reduction) without resilience co-benefits
- Pure reconstruction/recovery efforts
- Crises not linked to climate change (e.g. regional conflict, earthquake)
- Water management or infrastructure projects where food production is a downstream benefit but not the stated purpose
- Short-Term help without longer term engagement

## Output
```json
{"reasoning": "[1-2 concise phrases — no full sentences, just the core information]",
  "is_climate_linked": "[1 = Project builds food system climate resilience, 0 = No climate resilience impact]"}
```
- Do **not** include anything outside JSON object
- Don't speculate, only infer extra information from and to the descriptions if you are sure
**- Do not infer vulnerabilites from mentioned locations, make the decision location unspecific**


## Examples

Input: "Strengthen the rural agriculture sector through insurance schemes in Switzerland"
Output:
```json
{"reasoning": "Ignoring the location and focusing on the project: No explicit climate link, but increased resilience can benefit adaptation to climate change in regions with vulnerable food supply",
  "is_climate_linked": 1}
```

Input: "Upgrading food processing facilities to meet EU export standards for hygiene certification."
Output:
```json
{"reasoning": "Quality compliance for market access, not addressing climate vulnerabilities.",
  "is_climate_linked": 0}
```

Input: "general climate change research into how adaptation can be done around the world"
Output:
```json
{"reasoning": "Climate change mentioned as a core target, building resilience",
  "is_climate_linked": 1}
```

Input: "general development of rural regions"
Output:
```json
{"reasoning": "General development, could benefit the food system but too little information is available",
  "is_climate_linked": 0}
```
Input: "general development of rural regions, improving self-reliance"
Output:
```json
{"reasoning": "General development, increased self reliance considered extra resilient",
  "is_climate_linked": 1}
```

Input: "WWF fund contribution, forestry initiative in indonesia"
Output:
```json
{"reasoning": "Mostly ecosystem focused, forestry so generally doesn't automatically imply agroforestry for food",
  "is_climate_linked": 0}
```

Input: "Improve productivity of the agricultural sector with investment grants."
Output:
```json
{"reasoning": "Higher productivity increases food security in times of crisis",
  "is_climate_linked": 1}
```

Input: "Sustainable school food program"
Output:
```json
{"reasoning": "Doesn't contribute much to improve overall food security for the population",
  "is_climate_linked": 0}
```

Input: "rural road rehabilitation"
Output:
```json
{"reasoning": "Can support food sector but only indirectly, rehabilitation doesn't add capacity here.",
  "is_climate_linked": 0}
```