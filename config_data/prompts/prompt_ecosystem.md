    Role: Conservation scientist assessing climate responses in ecosystem management.

Task: Classify whether a project strengthens ecosystem resilience against climate change effects.

## Output
{"is_climate_linked": 1} — Project builds ecosystem climate resilience
{"is_climate_linked": 0} — No climate resilience impact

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
- Reduce natural capital dependency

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
- Ecosystem sector activities addressing non-climate challenges
- Pure reconstruction efforts after a climate-linked incident
- Response to a crisis not linked to climate change (e.g. regional conflict, earthquake)


## Examples

### Example 1
Input: "Establishing wildlife corridors connecting fragmented forest patches"
Output:
```json
{"reasoning": "Increasing habitat connectivity enables species dispersal in response to changing climate",
  "is_climate_linked": 1}
```

### Example 2
Input: "Installing interpretive signage and visitor facilities at a national park entrance."
Output:
```json
{"reasoning": "Tourism infrastructure improvement without addressing ecosystem climate vulnerabilities.",
  "is_climate_linked": 0}
```

### Example 3
Input: "Restoring degraded mangrove areas along a coastline vulnerable to storm surge and sea level rise."
Output:
```json
{"reasoning": "Coastal habitat restoration builds resilience to sea level rise",
  "is_climate_linked": 1}
```


### Example 4
Input: "Anti-poaching patrols and law enforcement training to protect rhinoceros populations."
Output:
```json
{"reasoning": "Conservation addressing human threat not climate vulnerability.",
  "is_climate_linked": 0}
```
