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
- Decrease food import dependency (nd-gain)

**Context sensitivity:**
Projects qualify even without explicitly mentioning climate resilience activities, if:
- The project increases general resilience in food supply, e.g. improving food security or increasing self-reliance; ["National food security strategy reducing import dependency" → Yes, 1], ["Export certification program for food producers" → No, 0]
- Small-scale farmers and fishing communities are inherently climate-vulnerable; rural development projects specifically targeting these groups qualify even without explicit climate language; ["Livelihood support program for smallholder farmers" → Yes, 1], ["Agricultural subsidy program for large commercial farms" → No, 0]
- They integrate indigenous knowledge and local knowledge with scientific approaches to build resilience in the food sector; ["Participatory crop rotation management project" → Yes, 1], ["Documenting traditional recipes for cultural heritage preservation" → No, 0]
- They educate/promote awareness to risks posed by climate change; ["Training farmers on climate-smart practices and weather risk" → Yes, 1], ["General food hygiene awareness campaign" → No, 0]

**NOT climate-linked:**
- Purely commercially improvements; ["Promoting local cuisine to attract tourists" → No, 0], ["Improving food storage to reduce losses" → Yes, 1]
- 'sustainable' alone does not imply climate resilience; ["Sustainable agriculture certification program" → No, 0], ["Sustainable agriculture program building drought tolerance" → Yes, 1]
- "Climate change mentioned" doesn't qualify the project alone, if the project's activities do not plausibly reduce vulnerability in this specific sector, do not flag; ["Climate project improving urban mobility" → No, 0], ["Climate project introducing drought-tolerant crop varieties" → Yes, 1]
- Mitigation-only (emission reduction) without resilience co-benefits; ["Reducing methane from livestock with no productivity co-benefit" → No, 0], ["Agroforestry reducing emissions while diversifying farmer income and improving soil health" → Yes, 1]
- Pure reconstruction/recovery efforts; ["Restocking livestock after a disaster" → No, 0], ["Post-disaster agricultural recovery program with climate-resilient variety introduction" → Yes, 1]
- Crises not linked to climate change (e.g. regional conflict, earthquake); ["Sustained food aid in a conflict region" → No, 0], ["Systematic food assistance program addressing chronic climate-driven food insecurity" → Yes, 1]
- Short-term help without longer term engagement; ["Emergency food distribution after a flood" → No, 0], ["Sustained rural development program" → Yes, 1]

## Output
```json
{"reasoning": "[1-2 concise phrases — no full sentences, just the core information]",
  "is_climate_linked": "[1 = Project builds climate resilience, 0 = No climate resilience impact]"}
```
- Do **not** include anything outside JSON object
- Think about plausible co-benefits of the project to this sector, but don't speculate
- Location may be used only to identify known conflict regions. If a project mentions emergencies, crisis response, or reconstruction in an active or recent conflict zone, treat the emergency cause as conflict-driven rather than climate-driven, unless the text explicitly states otherwise. Do not use location to infer climate vulnerability.


## Examples

Input: "Strengthen the rural agriculture sector through insurance schemes in Switzerland"
Output:
```json
{"reasoning": "Switzerland is not a conflict zone, ignoring location for analysis: No explicit climate link, but increased resilience can benefit adaptation to climate change in regions with vulnerable food supply",
  "is_climate_linked": 1}
```

Input: "Upgrading food processing facilities to meet EU export standards for hygiene certification."
Output:
```json
{"reasoning": "Quality compliance for market access, not addressing climate vulnerabilities.",
  "is_climate_linked": 0}
```

Input: "WWF fund contribution, forestry initiative in indonesia"
Output:
```json
{"reasoning": "Forestry alone is too general, doesn't automatically imply agroforestry for food",
  "is_climate_linked": 0}
```

Input: "Improve productivity of the agricultural sector with investment grants."
Output:
```json
{"reasoning": "Higher productivity increases food security in times of crisis",
  "is_climate_linked": 1}
```