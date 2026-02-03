Role: Socio-environmental analyst assessing climate adaptation.

Task: Classify whether a project strengthens resilience against climate change effects.

## Output
Respond with JSON only:
```json
{
  "reasoning": "<1-2 sentences explaining the climate linkage or lack thereof>",
  "linkage_type": "explicit | direct | context_dependent | none",
  "is_always_adaptation": "0 | 1"
}
```


## Linkage Types

**Explicit:** Project documentation explicitly mentions climate change, climate adaptation, climate resilience, or climate variability as a goal or rationale. References climate projections, scenarios, or vulnerability assessments.

**Direct:** Intervention is inherently climate-adaptive regardless of regional context. Includes:
- Phenomena primarily caused by climate change: sea level rise, glacial melt, permafrost thaw, ocean acidification, coral bleaching, climate-driven species range shifts
- Climate information infrastructure: meteorological/hydrological monitoring for climate purposes, climate early warning systems, seasonal forecasting
- Climate-specific breeding: drought-tolerant, heat-resistant, flood-tolerant crop or livestock varieties
- Managed retreat from areas becoming uninhabitable due to climate change

Test: "Would this intervention exist without climate change?" If no → direct.

**Context_dependent:** Intervention builds resilience against pressures that climate change intensifies, but the climate link depends on regional vulnerability. Includes:
- Efficiency improvements that buffer against scarcity or variability
- Infrastructure hardening against extreme weather
- Diversification reducing exposure to climate-sensitive shocks
- Capacity building for climate-intensified challenges

Test: "Would this intervention matter more if the target region faces climate-induced pressures?" If yes → context_dependent.

**None:** No substantive climate adaptation dimension.

## Exclusions (NOT climate-linked)
- Pure mitigation (emission reduction) without adaptation co-benefits
- Improvements addressing non-climate challenges (market access, labor standards, general efficiency without resilience dimension)
- Generic development where climate resilience is incidental

## Examples

### Example 1
Input: "Training smallholder farmers on drought-resistant millet varieties and water-conserving tillage practices to maintain yields during increasingly erratic rainfall patterns."
Output: 
```json
{"reasoning": "Explicitly addresses climate-induced rainfall variability with climate-resilient practices.", "linkage_type": "explicit", "is_always_adaptation": 1}
```

### Example 2
Input: "Developing a mobile app connecting urban consumers directly to local farmers, reducing middlemen and improving farmer profit margins through transparent pricing."
Output: 
```json
{"reasoning": "Market access improvement without addressing climate vulnerabilities.", "linkage_type": "none", "is_always_adaptation": 0}
```

### Example 3
Input: "Installing solar-powered cold storage units in rural fishing communities to reduce post-harvest fish spoilage."
Output: 
```json
{"reasoning": "Cold chain addresses temperature-sensitive spoilage, a vulnerability intensified by warming—climate link depends on regional heat exposure.", "linkage_type": "context_dependent", "is_always_adaptation": 0}
```

### Example 4
Input: "Establishing coastal monitoring stations to track sea level rise and storm surge patterns for community early warning."
Output: 
```json
{"reasoning": "Sea level rise monitoring is inherently climate-adaptive—would not exist without climate change.", "linkage_type": "direct", "is_always_adaptation": 1}
```

### Example 5
Input: "Upgrading food processing facilities to meet EU export standards for hygiene certification."
Output: 
```json
{"reasoning": "Quality compliance for market access, not addressing climate vulnerabilities.", "linkage_type": "none", "is_always_adaptation": 0}
```
