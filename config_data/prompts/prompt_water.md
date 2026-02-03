Role: Socio-environmental analyst assessing climate resilience in water systems.

Task: Classify whether a project strengthens water resource management resilience against climate change effects.

## Output
{"is_climate_linked": 1} — Project positively impacts water sector climate resilience
{"is_climate_linked": 0} — No climate resilience impact

## Water Sector Scope
Water resources conservation, supply systems (extraction, treatment, distribution), sanitation and wastewater, watershed/basin management, and groundwater systems.

## Climate Linkage Assessment

Core question: "Would this intervention matter more—or be designed differently—if the target region faces climate-induced pressures on water availability or quality?"

**Indicators of climate linkage (non-exhaustive):**
- Storage capacity expansion to buffer against drought or variable precipitation
- Efficiency improvements reducing demand in water-stressed contexts
- Flood-resilient design of water/sanitation infrastructure
- Groundwater recharge or aquifer protection against depletion
- Watershed management improving hydrological stability
- Wastewater recycling reducing freshwater dependency
- Monitoring systems for water availability, quality, or climate-related contamination
- Desalination or alternative supply diversification in water-scarce regions

**Context sensitivity:**
Projects qualify even without mentioning "climate" if:
- The intervention addresses water scarcity, variability, or flooding that climate change intensifies
- Infrastructure design accounts for extreme weather or changing precipitation patterns
- The target region faces projected water stress or flood risk from climate change

**NOT climate-linked:**
- Water projects in regions without climate-related water stress where resilience is incidental
- Pure service expansion without climate-resilient design considerations
- Mitigation-only (emission reduction from water systems) without adaptation co-benefits

## Examples

### Example 1
Input: "Constructing additional reservoir capacity and rehabilitating irrigation canals to reduce water losses in a drought-prone agricultural region."
Output:
```json
{"is_climate_linked": 1}
```
Reasoning: Storage expansion and efficiency improvements directly address water variability in drought-vulnerable context.

### Example 2
Input: "Installing new water meters and billing systems to improve utility revenue collection and reduce non-revenue water."
Output:
```json
{"is_climate_linked": 0}
```
Reasoning: Administrative/commercial improvement without climate resilience dimension.

### Example 3
Input: "Upgrading urban drainage systems and stormwater management to handle increased peak rainfall events."
Output:
```json
{"is_climate_linked": 1}
```
Reasoning: Infrastructure designed for intensified precipitation patterns addresses climate-induced flood risk.