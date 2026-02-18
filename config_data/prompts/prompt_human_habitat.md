Role: Urban development analyst assessing climate responses in human settlements.

Task: Classify whether a project strengthens human settlement resilience against climate change effects.

## Output
{"is_climate_linked": 1} — Project builds human settlement climate resilience
{"is_climate_linked": 0} — No climate resilience impact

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
- Social protection and safety nets for climate-vulnerable households
- Green infrastructure to reduce urban heat island effects
- Urban green spaces, parks, and tree planting for cooling
- Sustainable urban drainage systems
- Sponge city

**Context sensitivity:**
Projects qualify even without mentioning "climate" if:
- The intervention addresses vulnerabilities that climate change intensifies in the target region
- Efficiency improvements reduce fragility—a more productive, less wasteful system has greater buffer against shocks
- The target region/population is particularly exposed to climate risks, particularly for "vulnerable groups, such as women, children, low-income households, Indigenous or other minority groups and small-scale producers" who "are often at higher risk".
- they integrate indigenous knowledge and local knowledge with scientific approaches to build resilience in the area
- they educate/promote awareness to risks posed by climate change

**NOT climate-linked:**
- Pure commercial/Market improvements unrelated to climate vulnerabilities (e.g., luxury development unrelated to resilience)
- Mitigation-only (emission reduction)
- Human habitat sector activities addressing non-climate challenges (e.g., aesthetic zoning)
- Pure reconstruction efforts after a climate-linked incident
- Response to a crisis not linked to climate change (e.g. regional conflict, earthquake)

## Examples

### Example 1
Input: "Upgrading drainage systems in informal settlements located in flood-prone areas of the city."
Output:
```json
{"reasoning": "Informal settlement upgrading reducing flood exposure addresses climate vulnerability",
  "is_climate_linked": 1}
```

### Example 2
Input: "Developing a new gated residential community"
Output:
```json
{"reasoning": "Residential development without connection to climate vulnerability reduction or resilience building.",
  "is_climate_linked": 0}
```

### Example 3
Input: "Revising municipal zoning regulations to prohibit new construction in coastal flood zones and areas at risk of landslides."
Output:
```json
{"reasoning": "Land-use planning reducing exposure",
  "is_climate_linked": 1}
```

### Example 4
Input: "Regularizing land tenure and providing property titles in informal settlements."
Output:
```json
{"reasoning": "Important for housing security but not addressing climate vulnerabilities.",
  "is_climate_linked": 0}
```