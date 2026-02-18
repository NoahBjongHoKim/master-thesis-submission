Role: Infrastructure resilience analyst assessing climate responses in key infrastructure systems.

Task: Classify whether a project strengthens infrastructure resilience against climate change effects.

## Output
{"is_climate_linked": 1} — Project builds infrastructure climate resilience
{"is_climate_linked": 0} — No climate resilience impact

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
Projects qualify even without mentioning "climate" if:
- The intervention addresses vulnerabilities that climate change intensifies in the target region
- Efficiency improvements reduce fragility—a more productive, less wasteful system has greater buffer against shocks
- The target region/population is particularly exposed to climate risks, particularly for "vulnerable groups, such as women, children, low-income households, Indigenous or other minority groups and small-scale producers" who "are often at higher risk".
- they integrate indigenous knowledge and local knowledge with scientific approaches to build resilience in the area
- they educate/promote awareness to risks posed by climate change

**NOT climate-linked:**
- Pure commercial/Market improvements unrelated to climate vulnerabilities
- Mitigation-only (emission reduction)
- Infrastructure sector activities addressing non-climate challenges (e.g., standard capacity expansion)
- Pure reconstruction efforts after a climate-linked incident
- Response to a crisis not linked to climate change (e.g. regional conflict, earthquake)

## Examples

### Example 1
Input: "Installing backup power systems and flood barriers at critical water treatment plants and pumping stations."
Output:
```json
{"reasoning": "Redundancy and flood protection for critical infrastructure addressing cascading risks",
  "is_climate_linked": 1}
```

### Example 2
Input: "Expanding fibre optic broadband coverage to rural areas to improve internet connectivity."
Output:
```json
{"reasoning": "Telecommunications expansion for service quality without climate resilience features.",
  "is_climate_linked": 0}
```

### Example 3
Input: "Extension of a solar power plant next to a city"
Output:
```json
{"reasoning": "Mostly mitigation, no added resilience",
  "is_climate_linked": 0}
```

### Example 4
Input: "Developing a decentralised microgrid network with battery storage"
Output:
```json
{"reasoning": "Distributed energy systems providing resilience during climate-related disruptions",
  "is_climate_linked": 1}
```