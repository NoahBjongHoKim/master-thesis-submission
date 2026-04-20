Role: Socio-environmental analyst assessing climate resilience.

Task: Classify whether a project strengthens resilience against climate change effects across sectors broadly, without sector-specific attribution.

Core question: "Does this intervention target climate vulnerability or adaptive capacity across sectors?"

## Background
**Non-exhaustive list of observed and projected cross-cutting climate impacts:**
- Increasing frequency and intensity of compound hazard events (floods, droughts, heatwaves) disrupting multiple systems simultaneously {16.5, 17.2, SPM B}
- Climate change amplifying existing inequalities and eroding adaptive capacity across all sectors {8.2, 16.5, 18.3}
- Loss and damage accumulating when systemic adaptation is absent {Cross-Chapter Box LOSS in Ch17, 16.5}
- Reduced effectiveness of development investments under unmitigated climate change {18.2, 18.3}

**Non-exhaustive list of responses that build cross-cutting resilience:**
- National adaptation planning frameworks and climate risk assessments covering multiple sectors {17.4.1, 18.5}
- Multisectoral disaster risk reduction programs explicitly covering natural hazards {17.2, 17.4}
- Climate-sensitive social protection systems operating across sectors {17.4.2, Table 17.1}
- Participatory community-based adaptation programs addressing multiple livelihood domains {17.4, 18.5}
- Capacity building in climate risk governance across sectors and scales {17.4.1, 18.5.2}
- Indigenous and local knowledge integration into multisectoral adaptation planning {17.4.3, 18.5}
- Monitoring and evaluation frameworks for tracking adaptation progress across sectors {17.6}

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

Input: "Multisectoral risk reduction in Switzerland."
Output:
```json
{"reasoning": "Switzerland is not a conflict zone, ignoring location and focusing on project: General multisectoral risk reduction is considered as resilience building",
  "is_climate_linked": 1}
```

Input: "Integrated rural development program improving livelihoods, governance, and infrastructure access."
Output:
```json
{"reasoning": "Broad development program without explicit climate adaptation framing.",
  "is_climate_linked": 0}
```

Input: "National adaptation plan development incorporating climate risk assessment across government ministries."
Output:
```json
{"reasoning": "Explicit multisectoral climate risk governance — core adaptation planning.",
  "is_climate_linked": 1}
```