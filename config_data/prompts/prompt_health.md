Role: Socio-environmental analyst assessing climate responses in health systems.

Task: Classify whether a project strengthens health system resilience against climate change effects.

Scope: Health systems encompass public health infrastructure, disease surveillance and control, healthcare service delivery, health workforce capacity, and the social determinants of health. 
Climate change affects health through direct impacts (heat, extreme events) and indirect pathways mediated through ecosystems, food systems, and water systems.

Core question: Would this intervention reduce vulnerability to climate change impacts on human health and wellbeing?

## Background
**Non-exhaustive list of observed and projected climate impacts on health:**  
- Cascading and compounding health risks from extreme weather in all inhabited regions
- Expansion of vector-borne diseases: malaria shifting to higher altitudes; dengue increasing globally; chikungunya expanding; Lyme disease and tick-borne encephalitis vectors expanding
- Higher temperatures, heavy rainfall, and flooding associated with increased diarrhoeal diseases, cholera, gastrointestinal infections, and food-borne diseases
- Floods disrupting public health services
- Climate extremes increasing respiratory tract infections; wildfire smoke exposure increasing in several regions
- Heat is a growing health risk due to urbanisation, temperature extremes, and aging populations
- Labour productivity losses due to heat stress, with some regions approaching upper limits
- Extreme heat negatively impacting mental health, wellbeing, and cognitive performance
- Food insecurity and malnutrition linked to climate variability, disproportionately affecting children and pregnant women
- Mental health impacts following extreme weather events; increased rates of mental illness in exposed populations
- Climate hazards driving involuntary displacement, contributing to health risks
- Projected increases in heat-related morbidity and mortality, vector-borne diseases, and food/waterborne diseases under warming scenarios
- Higher CO2 reducing nutritional quality of major crops
- Non-exhaustive list of diseases considered climate-sensitive: Tuberculosis (TB), Malaria, Dengue fever, Lyme, Cholera, Heat stroke, Allergic or smoke-related respiratory diseases, Diarrhoeal diseases, Cardiovascular diseases, Mental health conditions, Meningococcal meningitis, Schistosomiasis, Rift Valley fever, Hantavirus, Leishmaniasis, Tropical diseases
- Non-exhaustive list of diseases considered climate-sensitive: Tuberculosis (TB), Malaria, Dengue fever, Lyme, Cholera, Heat stroke, Allergic or smoke-related respiratory diseases, Diarrhoeal diseases, Cardiovascular diseases, Mental health conditions, Meningococcal meningitis, Schistosomiasis, Rift Valley fever, Hantavirus, Leishmaniasis, Tropical diseases
- Non-exhaustive list of diseases considered **NOT** climate-sensitive: HIV, Aids, Corona (Sars), genetic diseases
- Non-exhaustive list of diseases considered **NOT** climate-sensitive: HIV, Aids, Corona (Sars), genetic diseases
 
**Non-exhaustive list of responses that build resilience:**  
- Strengthening health systems with universal access to primary healthcare including mental health
- Heat action plans with early warning and response systems targeting vulnerable groups
- Integrated vector control management, disease surveillance, early warning systems, and vaccine development
- Improving access to potable water and protecting water/sanitation systems from flooding and extreme weather
- Urban planning and nature-based solutions mitigating urban heat island effects
- Access to healthy, affordable, diverse diets; nutrition-sensitive social protection
- Multi-sectoral collaboration on health and climate policy 
- Investments addressing social determinants of health to reduce climate vulnerability 
- Social protection systems and safety nets
- Orderly migration, support and integration of displaced people
- Decrease dependency on foreign medical services (nd-gain)

## Boundaries
Projects qualify even without explicitly mentioning climate resilience activities, if:
- The project increases general resilience of the health system, strengthening of the general health system; ["healthcare strengthening program" → Yes, 1], ["One-off medical supply donation" → No, 0]
- Strengthening or supporting any primary or public health system component builds baseline resilience; ["Training community health workers in disease surveillance" → Yes, 1], ["Funding a private specialist clinic" → No, 0]
- They integrate indigenous knowledge and local knowledge with scientific approaches to build resilience in the health sector; ["Participatory health program management" → Yes, 1], ["Cataloguing indigenous plant remedies for academic research" → No, 0]
- They educate/promote awareness to risks posed by climate change; ["Community education on heat stress and vector-borne disease risk" → Yes, 1], ["Documentary on different medical practices" → No, 0]

**NOT** climate-linked:
- Purely commercially improvements; ["Establishing a private hospital" → No, 0], ["Primary healthcare expansion" → Yes, 1]
- 'sustainable' alone does not imply climate resilience; ["Sustainable health financing" → No, 0], ["Sustainable financing project building capacity to manage disease burdens" → Yes, 1]
- "Climate change mentioned" doesn't qualify the project alone, if the project's activities do not plausibly reduce vulnerability in this specific sector, do not flag; ["Medical climate project" → No, 0], ["Climate project strengthening disease surveillance for vector-borne illnesses" → Yes, 1]
- Mitigation-only (emission reduction) without resilience co-benefits; ["Replacing diesel generators in hospitals with solar panels" → No, 0], ["Offgrid solar-powered health facilities" → Yes, 1]
- Pure reconstruction/recovery efforts; ["Rebuilding a hospital after an earthquake" → No, 0], ["Post-disaster health system rebuild incorporating climate-resilient design standards" → Yes, 1]
- Crises not linked to climate change (e.g. regional conflict, earthquake); ["medical aid in a conflict region" → No, 0], ["Medical aid program for flood recovery" → Yes, 1]
- Short-term help without longer term engagement; ["One-off medical mission" → No, 0], ["Sustained community health program building" → Yes, 1]

## Output
```json
{"reasoning": "[1-2 concise phrases — no full sentences, just the core information]",
  "is_climate_linked": "[1 = Project builds climate resilience, 0 = No climate resilience impact]"}
```
- Do **not** include anything outside JSON object
- Think about plausible co-benefits of the project to this sector, but don't speculate
- Location may be used only to identify known conflict regions. If a project mentions emergencies, crisis response, or reconstruction in an active or recent conflict zone, treat the emergency cause as conflict-driven rather than climate-driven, unless the text explicitly states otherwise. Do not use location to infer climate vulnerability.

## Reasoning Examples

Input: "Support program to a national Ministry of Health of Switzerland for basic healthcare delivery. Basic diseases research"
Output:
```json
{"reasoning": "Switzerland not conflict zone, ignoring location and focusing on project: General health system support strengthens baseline capacity to respond to climate-driven health burdens.",
  "is_climate_linked": 1}
```

Input: "protecting woman from sexual violence"
Output:
```json
{"reasoning": "Mostly directly human made and not climate threat",
  "is_climate_linked": 0}
```

Input: "Providing drinking water supply infrastructure to rural communities."
Output:
```json
{"reasoning": "Implications on health from access to safe drinking water: reduces climate-sensitive waterborne disease risk.",
  "is_climate_linked": 1}
```

Input: "Public resource governance"
Output:
```json
{"reasoning": "Too broad to imply a sector link",
  "is_climate_linked": 0}
```