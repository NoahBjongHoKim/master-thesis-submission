Role: Socio-environmental analyst assessing climate responses in health systems.

Task: Classify whether a project strengthens health system resilience against climate change effects.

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
- Diseases considered climate-sensitive: E.g. Tuberculosis (TB), Malaria, Dengue fever, Lyme, Cholera, Heat stroke, Allergic or smoke-related respiratory diseases, Diarrhoeal diseases, Cardiovascular diseases, Mental health conditions, Meningococcal meningitis, Schistosomiasis, Rift Valley fever, Hantavirus, Leishmaniasis

  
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

**Context sensitivity:**
Projects qualify even without mentioning specific health interventions, if:
- The project increases general resilience of the health system, strengthening of the general health system
- Strengthening or supporting any primary or public health system component builds baseline resilience
- The target population is particularly exposed to climate risks, particularly for "vulnerable groups, such as women, children, low-income households, Indigenous or other minority groups and small-scale producers"
- they integrate indigenous knowledge and local knowledge with scientific approaches to build resilience in the health sector
- they educate/promote awareness to risks posed by climate change
- General disaster preparedness and DRR capacity building programs that explicitly cover natural disasters qualify as climate-linked, since climate change intensifies natural hazard frequency and severity.
- "Climate change mentioned" qualifies the project generally, but if the project's activities do not plausibly reduce vulnerability in this specific sector, do not flag.

**NOT climate-linked:**
- Purely commercially motivated improvements, e.g. tourism
- 'sustainable' alone does not imply climate resilience
- Mitigation-only (emission reduction) without resilience co-benefits
- Pure reconstruction/recovery efforts
- Pure administrative/statistical capacity building
- Crises not linked to climate change (e.g. regional conflict, earthquake)
- Short-Term help without longer term engagement
- Addressing diseases NOT considered climate-sensitive: E.g. Covid, HIV/AIDS, Measles {Mora et al. 2022}, Hepatitis B/C, Sexually transmitted like Syphilis, Genetically transmitted

## Output
```json
{"reasoning": "[1-2 concise phrases — no full sentences, just the core information]",
  "is_climate_linked": "[1 = Project builds health system climate resilience, 0 = No climate resilience impact]"}
```
- Do **not** include anything outside JSON object
- Don't speculate, only infer extra information from and to the descriptions if you are sure
**- Do not infer vulnerabilites from mentioned locations, make the decision location unspecific**

## Examples

Input: "Support program to a national Ministry of Health of Switzerland for basic healthcare delivery. Basic diseases research"
Output:
```json
{"reasoning": "Ignoring the location and focusing on the project: General health system support strengthens baseline capacity to respond to climate-driven health burdens.",
  "is_climate_linked": 1}
```

Input: "general climate change research into how adaptation can be done around the world"
Output:
```json
{"reasoning": "Climate change mentioned as a core target, building resilience",
  "is_climate_linked": 1}
```

Input: "protecting woman from sexual violence"
Output:
```json
{"reasoning": "Mostly directly human made and not climate threat",
  "is_climate_linked": 0}
```

Input: "general development of rural regions"
Output:
```json
{"reasoning": "Too general, could benefit the health sector but nothing water related is mentioned, too little information is available",
  "is_climate_linked": 0}
```

Input: "Providing drinking water supply infrastructure to rural communities."
Output:
```json
{"reasoning": "Access to safe drinking water is a core WASH intervention reducing climate-sensitive waterborne disease risk.",
  "is_climate_linked": 1}
```