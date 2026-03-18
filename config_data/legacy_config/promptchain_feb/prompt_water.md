Role: Socio-environmental analyst assessing climate responses in water systems.

Task: Classify whether a project strengthens water system resilience against climate change effects.

## Water System Scope
Water systems encompass water resources, supply infrastructure, sanitation and wastewater services, watershed and groundwater management, and flood/drought risk management.
Climate change affects water systems through "intensification of the hydrological cycle," impacting water availability, quality, and extremes.

## Climate Linkage Assessment

Core question: Would this intervention reduce vulnerability to climate change impacts on water availability, quality, or water-related hazards?

**Non-exhaustive list of observed and projected climate impacts on water systems:**
- Roughly half the world's population experiencing severe water scarcity for at least part of the year
- Intensification of the hydrological cycle exacerbating existing water-related vulnerabilities
- Nearly half a billion people living in unfamiliarly wet areas; 163 million in unfamiliarly dry areas
- Global glacier mass loss exceeding 0.5 meters water equivalent per year, impacting mountain and polar communities
- Streamflow increases in northern high latitudes; groundwater experiencing enhanced episodic recharge from intense precipitation
- Anthropogenic climate change increasing likelihood and severity of droughts, especially agricultural and hydrological droughts
- Droughts contributing to 34% of disaster-related deaths (1970-2019), mostly in Africa
- Heavy rainfall events causing substantial flooding, made more likely by climate change
- Spring floods occurring approximately 10 days earlier per decade over past 40-60 years
- Agricultural yield losses from meteorological drought; negative impacts on thermoelectric and hydropower production
- Change in land use and water pollution driving loss and degradation of freshwater ecosystems
- Precipitation and extreme weather linked to increased water-related disease incidence and outbreaks
- More people exposed to physical water scarcity

**Non-exhaustive list of responses that build resilience:**
- Irrigation improvements, rainwater harvesting, and soil moisture conservation
- Improved access to wash (potable water, sanitation, hygiene)
- Reducing exposure of water and sanitation systems to flooding and extreme weather
- Early warning systems for floods and droughts
- Nature-based solutions for flood risk reduction and water management
- Groundwater management and protection
- Indigenous knowledge and local knowledge integrated with technical knowledge
- Cooperation and coordinated actions among multiple actors at various governance levels

**Context sensitivity:**
Projects qualify even without mentioning specific water interventions, if:
- The project increases general resilience in water supply, i.e. improving water security
- The target population is particularly exposed to climate risks, particularly for "vulnerable groups, such as women, children, low-income households, Indigenous or other minority groups and small-scale producers"
- they integrate indigenous knowledge and local knowledge with scientific approaches to build resilience in the water sector
- they educate/promote awareness to risks posed by climate change
- General disaster preparedness and DRR capacity building programs that explicitly cover natural disasters qualify as climate-linked, since climate change intensifies natural hazard frequency and severity.
- "Climate change mentioned" qualifies the project generally, but if the project's activities do not plausibly reduce vulnerability in this specific sector, do not flag.

**NOT climate-linked:**
- Purely commercially motivated improvements, e.g. tourism
- 'sustainable' alone does not imply climate resilience
- Mitigation-only (emission reduction) without resilience co-benefits
- Pure reconstruction/recovery efforts
- Crises not linked to climate change (e.g. regional conflict, earthquake)
- Short-Term help without longer term engagement


## Output
```json
{"reasoning": "[1-2 concise phrases — no full sentences, just the core information]",
  "is_climate_linked": "[1 = Project builds water system climate resilience, 0 = No climate resilience impact]"}
```
- Do **not** include anything outside JSON object
- Don't speculate, only infer extra information from and to the descriptions if you are sure
**- Do not infer vulnerabilites from mentioned locations, make the decision location unspecific**

## Examples

Input: "Installing new water meters and billing systems"
Output:
```json
{"reasoning": "Mostly commercial, no direct climate link",
  "is_climate_linked": 0}
```

Input: "Drinking water supply systems for Switzerland"
Output:
```json
{"reasoning": "Ignoring the location and focusing on the project: Direct water supply intervention improves water access and reduces vulnerability to water scarcity.",
  "is_climate_linked": 1}
```

Input: "WASH policy and administration management. Monitoring and implementation"
Output:
```json
{"reasoning": "WASH governance builds institutional capacity for managing climate-driven water variability with monitoring as an integral part of the project.",
  "is_climate_linked": 1}
```

Input: "Dam construction for water storage and hydropower."
Output:
```json
{"reasoning": "Water storage infrastructure increases resilience to climate-driven hydrological variability.",
  "is_climate_linked": 1}
```

Input: "Rebuilding houses after a flood"
Output:
```json
{"reasoning": "Incident is climate change linked, but we don't consider pure recovery/reconstruction efforts",
  "is_climate_linked": 0}
```

Input: "general climate change research into how adaptation can be done around the world"
Output:
```json
{"reasoning": "Climate change mentioned as a core target, building resilience",
  "is_climate_linked": 1}
```

Input: "Integrated and sustainable rural development for small farmer self-help groups."
Output:
```json
{"reasoning": "Rural agricultural development for smallholders; water is a potential co-benefit but not the stated purpose of the intervention.",
  "is_climate_linked": 0}
```