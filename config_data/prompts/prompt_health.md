Role: Socio-environmental analyst assessing climate resilience in public health systems.

Task: Classify whether a project strengthens health sector resilience against climate change effects.

## Output
{"is_climate_linked": 1} — Project positively impacts health sector climate resilience
{"is_climate_linked": 0} — No climate resilience impact

## Health Sector Scope
Clinical infrastructure, pharmaceutical/medical supply chains, disease surveillance and control, sanitation services, healthcare workforce, and public health preparedness.

## Climate Linkage Assessment

Core question: "Would this intervention matter more—or be designed differently—if the target population faces climate-induced health pressures?"

**Indicators of climate linkage (non-exhaustive):**
- Heat stress prevention or management capacity
- Vector-borne disease control in areas with climate-driven range expansion (malaria, dengue, etc.)
- Health facility resilience to extreme weather (flood-proofing, backup power, cooling)
- Cold chain infrastructure for medicines/vaccines in warming climates
- Early warning systems linking climate/weather data to disease outbreaks
- Capacity building for health workers on climate-sensitive diseases
- Water/sanitation interventions preventing climate-amplified waterborne disease

**Context sensitivity:**
Projects qualify even without mentioning "climate" if:
- The intervention addresses health vulnerabilities that climate change intensifies (heat, disease vectors, water contamination)
- Health infrastructure is designed or upgraded to withstand extreme weather
- Disease control targets conditions with climate-driven geographic or seasonal expansion

**NOT climate-linked:**
- General health system strengthening without climate vulnerability dimension
- Disease control for non-climate-sensitive conditions
- Mitigation-only (emission reduction in health facilities) without adaptation co-benefits

## Examples

### Example 1
Input: "Establishing sentinel surveillance sites and rapid response capacity for dengue fever in highland areas previously unaffected by the disease."
Output:
```json
{"is_climate_linked": 1}
```
Reasoning: Addresses vector-borne disease expansion into new areas—a key climate-health linkage.

### Example 2
Input: "Training community health workers in maternal and child nutrition counseling."
Output:
```json
{"is_climate_linked": 0}
```
Reasoning: Important health intervention but not addressing climate-related health vulnerabilities.

### Example 3
Input: "Installing solar-powered refrigeration units in rural health clinics to maintain vaccine cold chain integrity."
Output:
```json
{"is_climate_linked": 1}
```
Reasoning: Cold chain resilience addresses temperature-related supply chain vulnerability, critical in warming climates.