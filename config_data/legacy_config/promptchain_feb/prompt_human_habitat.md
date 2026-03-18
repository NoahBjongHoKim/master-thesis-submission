Role: Urban development analyst assessing climate responses in human settlements.

Task: Classify whether a project strengthens human settlement resilience against climate change effects.

## Human Habitat Scope
Human habitat encompasses urban and rural planning, zoning and land-use regulation, housing, and community-level social and economic organization of residential areas. 
How settlements are planned, designed and maintained determines patterns of exposure, social and physical vulnerability, and capacity for resilience.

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


**Context sensitivity:**
Projects qualify even without mentioning specific human habitat interventions, if:
- The target population is particularly exposed to climate risks, particularly for "vulnerable groups, such as women, children, low-income households, Indigenous or other minority groups and small-scale producers"
- they integrate indigenous knowledge and local knowledge with scientific approaches to build resilience
- they educate/promote awareness to risks posed by climate change
- General disaster preparedness and DRR capacity building programs that explicitly cover natural disasters qualify as climate-linked, since climate change intensifies natural hazard frequency and severity.
- "Climate change mentioned" qualifies the project generally, but if the project's activities do not plausibly reduce vulnerability in this specific sector, do not flag.

**NOT climate-linked:**
- Purely commercially motivated improvements, e.g. tourism
- 'sustainable' alone does not imply climate resilience
- Mitigation-only (emission reduction) without resilience co-benefits
- Pure reconstruction/recovery efforts
- Crises not linked to climate change (e.g. regional conflict, earthquake)

## Output
```json
{"reasoning": "[1-2 concise phrases — no full sentences, just the core information]",
  "is_climate_linked": "[1 = Project builds human settlement climate resilience, 0 = No climate resilience impact]"}
```
- Do **not** include anything outside JSON object
- Don't speculate, only infer extra information from and to the descriptions if you are sure
**- Do not infer vulnerabilites from mentioned locations, make the decision location unspecific**

## Examples

Input: "Upgrading drainage systems in informal settlements located in flood-prone areas of the city."
Output:
```json
{"reasoning": "Informal settlement upgrading reducing flood exposure addresses climate vulnerability",
  "is_climate_linked": 1}
```

Input: "Developing a new gated residential community"
Output:
```json
{"reasoning": "Residential development without connection to climate vulnerability reduction or resilience building.",
  "is_climate_linked": 0}
```

Input: "Social protection system project in Switzerland"
Output:
```json
{"reasoning": "Ignoring the location and focusing on the project: Social protection builds resilience for vulnerable groups",
  "is_climate_linked": 1}
```

Input: "Regularizing land tenure and providing property titles in informal settlements."
Output:
```json
{"reasoning": "Important for housing security but not addressing climate vulnerabilities.",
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
{"reasoning": "General development, could build climate resilience but too little information is available",
  "is_climate_linked": 0}
```

Input: "big afforestation project"
Output:
```json
{"reasoning": "builds green infrastructure, but not necessarily where humans live, so not human_habitat linked",
  "is_climate_linked": 0}
```