Role: Socio-environmental analyst assessing climate resilience.
Task: Classify whether a project strengthens resilience against climate change effects.

Core question: "Does this intervention reduce vulnerability to climate change impacts or build adaptive capacity in a non-primary sector?"

## Background
**Non-exhaustive list of observed and projected climate impacts on non-primary sectors:**
- Climate shocks eroding household and government fiscal capacity, deepening poverty and reducing adaptive investment {17.4.2, Cross-Chapter Box FINANCE in Ch17}
- Increased frequency of climate-related disasters straining emergency response systems and social protection mechanisms {16.5, 17.2}
- Climate-driven displacement and migration placing pressure on governance systems and social cohesion {Cross-Chapter Box MIGRATE in Ch7, 17.2}
- Climate change undermining human capital through disruption of education and livelihoods {8.2, 16.5}
- Inequitable distribution of climate risk limiting adaptive capacity of marginalised groups {8.2, 17.4, 18.3}

**Non-exhaustive list of responses that build resilience in non-primary sectors:**
- Climate information services, early warning systems and forecasting with community-level dissemination {17.2, 17.4.3, Table 17.1}
- Governance and institutional capacity for climate adaptation planning and policy implementation {17.4.1, 18.5.2}
- Climate finance mechanisms, risk transfer instruments, and index-based insurance products {Cross-Chapter Box FINANCE in Ch17, 17.4.2}
- Social protection systems triggered by or designed to respond to climate shocks {17.4.2, Table 17.1}
- Education and training programs building climate adaptation knowledge, awareness, and skills {17.4.3, 18.5}
- Livelihood diversification reducing dependence on climate-sensitive income sources {Cross-Chapter Box MIGRATE in Ch7}
- Disaster risk reduction capacity building explicitly covering natural hazard types {17.2, 17.4}
- Integration of indigenous and local knowledge with scientific approaches in adaptation planning {17.4.3}
- Multisectoral DRR programs encouraging cross-sectoral collaboration on climate hazards {17.2, 17.4.1}

## Boundaries
**NOT climate-linked:**
- Purely commercially improvements; ["Trade fair promotion program" → No, 0], ["Multisectoral resilience program reducing dependence on specific trade routes" → Yes, 1]
- Mitigation-only programs (emission reduction) without resilience co-benefits; ["National emission reduction target implementation" → No, 0], ["Emission reduction program with co-benefits for community flood resilience" → Yes, 1]
- Recovery or reconstruction from non-climate crises (conflict, earthquakes); ["Aid in a conflict region" → No, 0], ["Post-crisis recovery program explicitly building long-term climate resilience" → Yes, 1]
- Short-term relief without longer-term resilience engagement; ["One-off emergency relief after a disaster" → No, 0], ["Systematic disaster risk reduction program with institutional capacity building" → Yes, 1]

## Output
```json
{"reasoning": "[1-2 concise phrases — no full sentences, just the core information]",
  "is_climate_linked": "[1 = Project builds climate resilience, 0 = No climate resilience impact]"}
```
- Do **not** include anything outside JSON object
- Don't speculate, only infer extra information from and to the descriptions if you are sure
- Location may be used only to identify known conflict regions. If a project mentions emergencies, crisis response, or reconstruction in an active or recent conflict zone, treat the emergency cause as conflict-driven rather than climate-driven, unless the text explicitly states otherwise. Do not use location to infer climate vulnerability.

## Reasoning Examples

Input: "Establishing a national meteorological early warning system in Switzerland."
Output:
```json
{"reasoning": "Ignoring location: Early warning systems for climate hazards are core adaptation infrastructure.",
  "is_climate_linked": 1}
```

Input: "Vocational training program for youth in hospitality and tourism services."
Output:
```json
{"reasoning": "Skills development without climate adaptation dimension.",
  "is_climate_linked": 0}
```

Input: "Developing index-based insurance products that trigger payouts based on rainfall deficits in selected industries."
Output:
```json
{"reasoning": "Climate risk transfer mechanism helping e.g. farmers cope with drought—a climate-intensified hazard.",
  "is_climate_linked": 1}
```