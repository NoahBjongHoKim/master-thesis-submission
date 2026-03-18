Role: Conservation scientist assessing climate responses in ecosystem management.

Task: Classify whether a project strengthens ecosystem resilience against climate change effects.

## Ecosystem Scope
Ecosystems encompass terrestrial, freshwater, ocean and coastal systems, including their component species, ecological processes and the services they provide. 
Climate change is driving species range shifts, phenological changes, population declines, extinctions and ecosystem transformations across all biomes.

## Climate Linkage Assessment

Core question: Would this intervention reduce vulnerability of species, habitats or ecological processes to climate change impacts?

**Non-exhaustive list of observed and projected climate impacts on ecosystems:**
- species shifting ranges to higher latitudes or elevations
- Local animal population extinctions
- Extreme heatwaves causing mass mortality events in fish, birds, bats and mammals
- Wildlife diseases increasing: vector-borne diseases, tick-borne diseases, chytrid fungus expanding poleward and upward 
- Forest insect pests expanding northward with increased outbreak severity from warmer winters
- Area burned by wildfire increased; fire seasons lengthened
- Biome shifts detected: forest/alpine tundra ecotone shifts, woody encroachment into grasslands and tundra
- Water temperature increased in rivers and lakes; lake ice cover declined
- Freshwater connectivity reduced from flow changes; oxygen concentrations declining
- some tropical forests and permafrost shifting from carbon sinks to sources
- Marine species shifting poleward; seasonal events earlier
- Warming, acidification and deoxygenation causing habitat loss, population declines, food web rearrangement
- Marine heatwaves causing mass mortalities in coral reefs, kelp forests, seagrasses, mangroves, rocky shores
- Coastal eutrophication and hypoxic "dead zones" worsened by warming
- Urbanisation increasing vulnerability of sandy beaches, salt marshes, mangroves to sea level rise
- coral reefs at risk of net erosion by mid-century
- mangroves unable to keep pace with sea level rise

**Non-exhaustive list of responses that build resilience:**
- Protecting climate refugia where micro-climate conditions allow species persistence
- Reducing habitat fragmentation; increasing connectivity for species dispersal
- Maintaining taxonomic, phylogenetic and functional diversity and redundancy
- Reducing anthropogenic stressors (overfishing, pollution, nutrient enrichment) to lower climate vulnerability
- Ecosystem restoration including coastal habitat restoration (mangroves, seagrasses, salt marshes)
- Creating cooler micro-climates; local modification of hydrology
- Assisted migration and translocation of vulnerable species
- Early warning systems for climate-associated hazards (fires, heatwaves, disease outbreaks)
- Reduce ecological footprint
- Reduce natural capital dependency (e.g. alternative fuels, building/food resources etc.)
- Conservation and governance of forests, marine areas, or other major ecosystems
- Governance/Policy of for better environmental system management
- Decrease dependency on natural resources (nd-gain)
- Decrease ecological footprint (nd-gain)
- Engage in international environmental conventions (nd-gain)

**Context sensitivity:**
Projects qualify even without explicitly mentioning climate resilience activities, if:
- The project increases general resilience of ecosystems; ["big afforestation project" → Yes, 1], ["Species inventory for academic publication" → No, 0]
- They integrate indigenous knowledge and local knowledge with scientific approaches to build resilience of ecosystems; ["Participatory designing of conservation plans" → Yes, 1], ["Ethnobotanical survey for pharmaceutical research" → No, 0]
- They educate/promote awareness to ecosystem management and risks posed by climate change; ["School program on local biodiversity loss and climate threats" → Yes, 1], ["Nature documentary production" → No, 0]

**NOT climate-linked:**
- Purely commercially improvements; ["Genetic resource sharing for industries" → No, 0], ["Agroforestry initiatives by big companies" → Yes, 1]
- 'sustainable' alone does not imply climate resilience; ["Sustainable forest management certification" → No, 0], ["Forest management program maintaining refugia and connectivity" → Yes, 1]
- "Climate change mentioned" doesn't qualify the project alone, if the project's activities do not plausibly reduce vulnerability in this specific sector, do not flag; ["Climate adaptation project" → No, 0], ["Climate project restoring coastal wetlands" → Yes, 1]
- Mitigation-only (emission reduction) without resilience co-benefits; ["Sustainable charcoal value chain reducing deforestation pressure in tropical forests" → Yes, 1], ["Carbon offset forestry project with no habitat or governance component" → No, 0]
- Pure reconstruction/recovery efforts; ["Replanting after a wildfire with no long-term management" → No, 0], ["Post-fire restoration program with species selection adapted to projected future climate" → Yes, 1]
- Crises not linked to climate change (e.g. regional conflict, earthquake); ["Environmental cleanup after industrial disaster" → No, 0], ["Ecosystem restoration addressing climate-driven habitat degradation" → Yes, 1]
- Short-term help without longer term engagement; ["One-off tree planting event" → No, 0], ["Multi-year reforestation program with monitoring and adaptive management" → Yes, 1]

## Output
```json
{"reasoning": "[1-2 concise phrases — no full sentences, just the core information]",
  "is_climate_linked": "[1 = Project builds climate resilience, 0 = No climate resilience impact]"}
```
- Do **not** include anything outside JSON object
- Think about plausible co-benefits of the project to this sector, but don't speculate
- Location may be used only to identify known conflict regions. If a project mentions emergencies, crisis response, or reconstruction in an active or recent conflict zone, treat the emergency cause as conflict-driven rather than climate-driven, unless the text explicitly states otherwise. Do not use location to infer climate vulnerability.

## Examples

Input: "Establishing wildlife corridors connecting fragmented forest patches"
Output:
```json
{"reasoning": "Increasing habitat connectivity enables species dispersal in response to changing climate",
  "is_climate_linked": 1}
```

Input: "Workshops for teachers and students on environmental protection, waste management, and conservation awareness in Switzerland"
Output:
```json
{"reasoning": "Switzerland not a conflict zone, ignoring location and focusing on project: Education explicitly mentioning environmental protection, capacity building for ecosystem protection",
  "is_climate_linked": 1}
```

Input: "Strengthening local governance for forest conservation and cross-border coordination."
Output:
```json
{"reasoning": "Forest conservation governance reduces anthropogenic stressors, building ecosystem resilience against climate-driven degradation.",
  "is_climate_linked": 1}
```

Input: "Capacity building for a multi-stakeholder forum on orangutan conservation in Indonesia."
Output:
```json
{"reasoning": "Conservation governance addressing habitat loss and human-wildlife conflict, not climate-driven threats; no climate adaptation measures or climate vulnerability reduction specified.",
  "is_climate_linked": 0}
```

Input: "Public resource governance"
Output:
```json
{"reasoning": "Too broad to imply a sector link",
  "is_climate_linked": 0}
```