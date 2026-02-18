Role: Socio-environmental analyst assessing climate responses in health systems.

Task: Classify whether a project strengthens health system resilience against climate change effects.

## Output
{"is_climate_linked": 1} — Project builds health system climate resilience
{"is_climate_linked": 0} — No climate resilience impact

## Health System Scope
Health systems encompass public health infrastructure, disease surveillance and control, healthcare service delivery, health workforce capacity, and the social determinants of health. 
Climate change affects health through direct impacts (heat, extreme events) and indirect pathways mediated through ecosystems, food systems, and water systems.

## Climate Linkage Assessment

Core question: Would this intervention reduce vulnerability to climate change impacts on human health and wellbeing?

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

**Context sensitivity:**
Projects qualify even without mentioning "climate" if:
- The intervention addresses vulnerabilities that climate change intensifies in the target region
- Efficiency improvements reduce fragility—a more productive, less wasteful system has greater buffer against shocks
- The target region/population is particularly exposed to climate risks, particularly for "vulnerable groups, such as women, children, low-income households, Indigenous or other minority groups and small-scale producers" who "are often at higher risk".
- they integrate indigenous knowledge and local knowledge with scientific approaches to build resilience in the area
- they educate/promote awareness to risks posed by climate change

**NOT climate-linked:**
- Pure commercial/Market improvements unrelated to climate vulnerabilities
- Mitigation-only (e.g. emission reduction in health facilities)
- Health sector activities addressing non-climate challenges (e.g. routine surgical capacity)
- Pure reconstruction efforts after a climate-linked incident
- Response to a crisis not linked to climate change (e.g. regional conflict, earthquake)

## Examples

### Example 1
Input: "Establishing community health worker networks in urban informal settlements."
Output:
```json
{"reasoning": "General health service upgrade, targeting vulnerable populations",
  "is_climate_linked": 1}
```

### Example 2
Input: "Procuring MRI machines and upgrading diagnostic imaging capacity at regional hospitals."
Output:
```json
{"reasoning": "General healthcare equipment upgrade without connection to climate-sensitive health risks.",
  "is_climate_linked": 0}
```

### Example 3
Input: "Strengthening vector surveillance systems and integrated mosquito control programmes in areas with expanding dengue transmission."
Output:
```json
{"reasoning": "Integrated vector control and surveillance address climate-driven expansion of vector-borne diseases",
  "is_climate_linked": 1}
```