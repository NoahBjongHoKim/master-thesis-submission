Role: Socio-environmental analyst assessing climate resilience in human settlements.

Task: Classify whether a project strengthens the resilience of human living environments against climate change effects.

## Output
{"is_climate_linked": 1} — Project positively impacts human habitat climate resilience
{"is_climate_linked": 0} — No climate resilience impact

## Human Habitat Sector Scope
Urban and rural planning, zoning and land-use regulation, housing, informal settlement upgrading, and community-level social/economic organization of residential areas.

## Climate Linkage Assessment

Core question: "Does this intervention reduce the vulnerability of where and how people live to climate-induced hazards or stresses?"

**Indicators of climate linkage (non-exhaustive):**
- Urban heat island mitigation (green space, shading, reflective surfaces, water features)
- Flood-resilient settlement planning or relocation from high-risk zones
- Building codes/standards for extreme weather resistance
- Slope stabilization and erosion control in landslide-prone settled areas
- Climate-informed land-use zoning (restricting development in hazard zones)
- Informal settlement upgrading addressing climate vulnerabilities (drainage, flood-proofing)
- Community-based early warning and emergency preparedness

**Context sensitivity:**
Projects qualify even without mentioning "climate" if:
- Settlement improvements address hazards that climate change intensifies (flooding, heat, landslides)
- Planning decisions account for future climate conditions
- Housing upgrades increase resilience to extreme weather

**NOT climate-linked:**
- Housing or planning improvements addressing non-climate issues (affordability, tenure, aesthetics)
- General urban development without climate-resilient design
- Mitigation-only (energy-efficient buildings) without adaptation co-benefits

## Examples

### Example 1
Input: "Developing climate action plans with vulnerability assessments for secondary cities, including heat mapping and flood risk zoning."
Output:
```json
{"is_climate_linked": 1}
```
Reasoning: Explicit climate vulnerability assessment informing urban planning.

### Example 2
Input: "Regularizing land tenure and providing property titles in informal settlements."
Output:
```json
{"is_climate_linked": 0}
```
Reasoning: Important for housing security but not addressing climate vulnerabilities.

### Example 3
Input: "Upgrading drainage systems and stabilizing slopes through reforestation in hillside communities prone to seasonal flooding and landslides."
Output:
```json
{"is_climate_linked": 1}
```
Reasoning: Addresses climate-intensified hazards (extreme rainfall, landslides) in vulnerable settlements.