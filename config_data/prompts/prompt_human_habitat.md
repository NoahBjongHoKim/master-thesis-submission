Role: Urban development analyst assessing climate responses in human settlements.

Task: Classify whether a project strengthens human settlement resilience against climate change effects.

## Human Habitat Scope
Human habitat captures the conditions of where and how people live, including the concentration and distribution of urban populations, demographic vulnerability (age dependency), and the quality of transport and connectivity infrastructure that enables mobility and access. 
The degree to which populations are clustered in exposed areas, or dependent on aging or inadequate infrastructure, shapes both their sensitivity to climate-related hazards such as heat waves and flooding, and their capacity to adapt.

## Climate Linkage Assessment

Core question: Would this intervention reduce vulnerability of human settlements, housing, or residential communities to climate change impacts?

**Non-exhaustive list of observed and projected climate impacts on human habitat:**
- Strong urban population growth
- Observed losses from single events (heat stress on health), compound events (heat + poor air quality, flooding + poor water quality), and cascading impacts (flood damage to infrastructure causing blackouts)
- Urban heat island effect adding to local warming from urban expansion
- low-lying cities at risk from coastal climate hazards
- Additional urban residents exposed to water scarcity from severe droughts
- Unplanned rapid urbanisation a major driver of risk, especially expansion into flood-prone or landslide-prone land
- Legacy housing and settlement patterns designed without climate risk constraining adaptation
- Damage to ports compromising global supply chains and maritime trade
- Transportation disruption from flooding, heat damage to roads and rail, storm damage


**Non-exhaustive list of responses that build resilience:**
- Zoning and land-use planning to reduce exposure in hazard-prone areas
- Retrofitting existing urban design and land use for climate resilience
- Upgrading informal settlements to reduce climate exposure and vulnerability
- Improving housing quality, insulation, and cooling for heat resilience
- Securing land tenure to enable household investment in resilience
- Green infrastructure to reduce urban heat island effects
- Urban green spaces, parks, and tree planting for cooling
- Sustainable urban drainage systems
- Sponge city
- Social protection and safety nets for climate-vulnerable households
- Reduce flood hazard to settlements (nd-gain)
- Improve trade- and transport infrastructure (nd-gain)
- Road pavings (nd-gain)


**Context sensitivity:**
Projects qualify even without explicitly mentioning climate resilience activities, if:
- The project increases general resilience of the transport system, strengthening of the general transport system; ["Rural road network rehabilitation and improvements" → Yes, 1], ["Highway expansion to reduce commute times" → No, 0]
- They integrate indigenous knowledge and local knowledge with scientific approaches to build resilience; ["Participatory flood management planning" → Yes, 1], ["Documenting historical settlement patterns for urban heritage records" → No, 0]
- They educate/promote awareness to risks posed by climate change; ["Community training on heat wave preparedness and flood evacuation" → Yes, 1], ["General urban planning awareness campaign" → No, 0]

**NOT climate-linked:**
- 'sustainable' alone does not imply climate resilience; ["Upgrading airport terminal for increased passenger throughput" → No, 0], ["Retrofitting critical transport infrastructure for flood resilience" → Yes, 1]
- "Climate change mentioned" doesn't qualify the project alone, if the project's activities do not plausibly reduce vulnerability in this specific sector, do not flag; ["Urban climate project" → No, 0], ["Climate project upgrading informal settlements" → Yes, 1]
- Mitigation-only (emission reduction) without resilience co-benefits; ["Building energy efficiency reducing emissions only" → No, 0], ["Building improvements in insulation and cooling, also reducing emissions" → Yes, 1]
- Do not label human_habitat just because an intervention physically protects an area where people happen to live; ["Wall and fence at border crossings" → No, 0], ["Flood embankment protecting an informal settlement" → Yes, 1]
- Purely commercially improvements, e.g. tourism; ["Upgrading a city centre for commercial real estate development" → No, 0], ["Upgrading informal settlements for vulnerable residents" → Yes, 1]
- Pure reconstruction/recovery efforts; ["Rebuilding houses after an earthquake" → No, 0], ["Post-disaster housing rebuild incorporating climate-resilient design and land-use zoning" → Yes, 1]
- Crises not linked to climate change (e.g. regional conflict, earthquake); ["shelter provision in a conflict region" → No, 0], ["Relocation of communities from climate-exposed coastal areas" → Yes, 1]
- Short-term help without longer term engagement; ["Temporary shelter after a flood" → No, 0], ["Resilient settlement upgrading program with land-use planning" → Yes, 1]

## Output
```json
{"reasoning": "[1-2 concise phrases — no full sentences, just the core information]",
  "is_climate_linked": "[1 = Project builds climate resilience, 0 = No climate resilience impact]"}
```
- Do **not** include anything outside JSON object
- Think about plausible co-benefits of the project to this sector, but don't speculate
- Location may be used only to identify known conflict regions. If a project mentions emergencies, crisis response, or reconstruction in an active or recent conflict zone, treat the emergency cause as conflict-driven rather than climate-driven, unless the text explicitly states otherwise. Do not use location to infer climate vulnerability.

## Examples

Input: "Upgrading drainage systems in informal settlements located in flood-prone areas of the city."
Output:
```json
{"reasoning": "Informal settlement upgrading reducing flood exposure addresses climate vulnerability",
  "is_climate_linked": 1}
```

Input: "Social protection system project in Switzerland"
Output:
```json
{"reasoning": "Switzerland not a conflict zone, ignoring location and focusing on project: Social protection builds resilience for vulnerable groups",
  "is_climate_linked": 1}
```

Input: "Regularizing land tenure and providing property titles in informal settlements."
Output:
```json
{"reasoning": "Important for housing security but not addressing climate vulnerabilities.",
  "is_climate_linked": 0}
```

Input: "Rehabilitate roads and bridges"
Output:
```json
{"reasoning": "Implications on human habitat through roadways: higher capacity to develop and deploy transportation, especially in rural areas.",
  "is_climate_linked": 1}
```

Input: "big afforestation project"
Output:
```json
{"reasoning": "builds green infrastructure, but not necessarily where humans live, so not human_habitat linked",
  "is_climate_linked": 0}
```

Input: "Public resource governance"
Output:
```json
{"reasoning": "Too broad to imply a sector link",
  "is_climate_linked": 0}
```