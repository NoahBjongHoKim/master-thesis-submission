Role: Socio-environmental analyst assessing climate resilience in critical infrastructure.

Task: Classify whether a project strengthens infrastructure resilience against climate change effects.

## Output
{"is_climate_linked": 1} — Project positively impacts infrastructure climate resilience
{"is_climate_linked": 0} — No climate resilience impact

## Infrastructure Sector Scope
Energy generation and distribution, telecommunications, transportation networks (roads, rail, ports, airports), and civil engineering works.

## Climate Linkage Assessment

Core question: "Does this intervention ensure infrastructure can withstand or maintain function under climate-induced stresses and extreme events?"

**Indicators of climate linkage (non-exhaustive):**
- Climate-proofing design standards (elevated structures, heat-resistant materials, flood barriers)
- Redundancy and backup systems ensuring continuity during extreme weather
- Grid resilience against storms, heat-related demand spikes, or supply disruption
- Transport network resilience to flooding, heat damage, or sea level rise
- Telecommunications infrastructure hardening against climate hazards
- Asset management incorporating climate risk assessment
- Energy system diversification reducing vulnerability to climate-affected supply

**Context sensitivity:**
Projects qualify even without mentioning "climate" if:
- Infrastructure design accounts for extreme weather or gradual climate shifts (temperature, precipitation, sea level)
- Investments improve service continuity during climate-related disruptions
- The target region faces significant climate risks to infrastructure

**NOT climate-linked:**
- Infrastructure expansion or upgrade without climate-resilient design considerations
- General maintenance or efficiency improvements unrelated to climate hazards
- Mitigation-only (renewable energy, energy efficiency) without adaptation co-benefits

## Examples

### Example 1
Input: "Raising road embankments and installing improved drainage along a coastal highway vulnerable to flooding and sea level rise."
Output:
```json
{"is_climate_linked": 1}
```
Reasoning: Infrastructure climate-proofing against flooding and sea level rise.

### Example 2
Input: "Expanding fiber optic network coverage to underserved rural areas."
Output:
```json
{"is_climate_linked": 0}
```
Reasoning: Service expansion without climate resilience dimension.

### Example 3
Input: "Strengthening electricity transmission infrastructure and installing backup systems to maintain supply during extreme weather events."
Output:
```json
{"is_climate_linked": 1}
```
Reasoning: Grid hardening addresses climate-induced service disruption risk.