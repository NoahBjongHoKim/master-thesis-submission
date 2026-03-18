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
- Decrease water import dependency (nd-gain)
- Increase access to drinking water (nd-gain)

**Context sensitivity:**
Projects qualify even without explicitly mentioning climate resilience activities, if:
- The project increases general resilience in water supply, i.e. improving water security; ["Community water security program" → Yes, 1], ["Installing water meters and billing infrastructure" → No, 0]
- They integrate indigenous knowledge and local knowledge with scientific approaches to build resilience in the water sector; ["Participatory project management for watershed management" → Yes, 1], ["Documentary movie about indigenous water practices" → No, 0]
- They educate/promote awareness to risks posed by climate change; ["Training local officials on climate-driven flood and drought risk management" → Yes, 1], ["Public awareness campaign to drink more water" → No, 0]

**NOT climate-linked:**
- Purely commercially improvements; ["Upgrading water supply infrastructure at a luxury resort" → No, 0], ["Upgrading water supply infrastructure in the wider city" → Yes, 1]
- 'sustainable' alone does not imply climate resilience; ["Sustainable water project" → No, 0], ["Sustainable water management project reducing vulnerability to seasonal drought" → Yes, 1]
- "Climate change mentioned" doesn't qualify the project alone, if the project's activities do not plausibly reduce vulnerability in this specific sector, do not flag; ["Climate change adaptation project" → No, 0], ["Climate change adaptation project strengthening watershed governance" → Yes, 1]
- Mitigation-only (emission reduction) without resilience co-benefits, but note that also mainly mitigation projects can have a positive impact in this sector, co-benefitting resilience; ["Wastewater treatment plant reducing methane emissions" → No, 0], ["Wetland restoration reducing emissions while buffering flood and drought extremes" → Yes, 1]
- Pure reconstruction/recovery efforts; ["Rebuilding flood-damaged water infrastructure" → No, 0], ["Rebuilding flood-damaged water infrastructure with upgraded design standards for future flood resilience" → Yes, 1]
- Crises not linked to climate change (e.g. regional conflict, earthquake); ["water trucking in Sudan" → No, 0], ["water supply following drought" → Yes, 1]
- Short-term help without longer term engagement; ["Emergency water distribution following a flood" → No, 0], ["Systematic water access program" → Yes, 1]

## Output
```json
{"reasoning": "[1-2 concise phrases — no full sentences, just the core information]",
  "is_climate_linked": "[1 = Project builds climate resilience, 0 = No climate resilience impact]"}
```
- Do **not** include anything outside JSON object
- Think about plausible co-benefits of the project to this sector, but don't speculate
- Location may be used only to identify known conflict regions. If a project mentions emergencies, crisis response, or reconstruction in an active or recent conflict zone, treat the emergency cause as conflict-driven rather than climate-driven, unless the text explicitly states otherwise. Do not use location to infer climate vulnerability.

## Examples

Input: "Drinking water supply systems for Switzerland"
Output:
```json
{"reasoning": "Switzerland is not a conflict zone, so ignoring location and focusing on project: Direct water supply intervention improves water access and reduces vulnerability to water scarcity.",
  "is_climate_linked": 1}
```

Input: "Integrated and sustainable rural development for small farmer self-help groups."
Output:
```json
{"reasoning": "Rural agricultural development for smallholders; potentially water is touched but that is speculative",
  "is_climate_linked": 0}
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