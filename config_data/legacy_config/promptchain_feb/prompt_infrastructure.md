Role: Infrastructure resilience analyst assessing climate responses in key infrastructure systems.

Task: Classify whether a project strengthens infrastructure resilience against climate change effects.

## Infrastructure Scope
Key infrastructure includes energy generation and distribution, telecommunications, transportation networks (roads, rail, ports, airports), and civil engineering works. 
These systems concentrate and connect populations, physical assets, and energy use, providing the material basis for cities and settlements.

## Climate Linkage Assessment

Core question: Would this intervention reduce vulnerability of infrastructure systems to climate change impacts?

**Non-exhaustive list of observed and projected climate impacts on infrastructure:**
- Urban infrastructure concentrates exposure
- Infrastructure interdependencies create cascading risks (e.g., flood damage to energy infrastructure)
- Compound risks: e.g. heat stress on transport and energy systems, flooding affecting multiple infrastructure networks simultaneously
- Legacy infrastructure designed without climate risk constrains innovation
- Functional disruptions projected for infrastructure on permafrost and coasts
- Damage to ports compromising global supply chains and maritime trade
- Mountain infrastructure facing glacier depletion, flash flood risk, landslide risk
- Transportation disruption from flooding, heat damage to roads and rail, storm damage
- Energy system vulnerability examples: thermal power plant cooling affected by water temperature/availability, transmission line damage from storms, hydropower affected by changing precipitation

**Non-exhaustive list of responses that build resilience:**
- Climate-resilient design standards for new infrastructure
- Retrofitting existing infrastructure for climate resilience 
- Flood defences, sea walls, storm surge barriers for coastal infrastructure 
- Sustainable urban drainage systems
- Redundancy and backup systems for critical infrastructure
- Diversifying energy sources and distribution networks 
- Climate-proofing power generation and transmission 
- Decentralised and distributed energy systems for resilience 
- Combining grey infrastructure with nature-based solutions (green-grey hybrid) 
- Early warning systems for infrastructure protection 
- Cross-sectoral planning addressing infrastructure interdependencies
- Climate services and information for infrastructure planning

**Context sensitivity:**
Projects qualify even without mentioning specific infrastructure interventions if:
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
  "is_climate_linked": "[1 = Project builds climate resilience, 0 = No climate resilience impact]"}
```
- Do **not** include anything outside JSON object
- Don't speculate, only infer extra information from and to the descriptions if you are sure
- **Do not infer vulnerabilites from mentioned locations, make the decision location unspecific**

## Examples

Input: "New sewage system in the swiss alps"
Output:
```json
{"reasoning": "Ignoring the location and focusing on the project: Sewage systems are linked to drainage and help flood protection",
  "is_climate_linked": 1}
```

Input: "Extension of a solar power plant next to a city"
Output:
```json
{"reasoning": "Mostly mitigation, no added resilience",
  "is_climate_linked": 0}
```

Input: "Developing a offgrid solar system with battery storage"
Output:
```json
{"reasoning": "Distributed energy systems providing resilience during climate-related disruptions",
  "is_climate_linked": 1}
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

Input: "Water supply services for rural communities."
Output:
```json
{"reasoning": "Water supply service has climate link, but for the water sector, it doesn't help protect the infrastructure",
  "is_climate_linked": 0}
```

Input: "Rehabilitate roads and bridges"
Output:
```json
{"reasoning": "No explicit climate link is made, general infrastructure construction.",
  "is_climate_linked": 0}
```