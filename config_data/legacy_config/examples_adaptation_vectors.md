## EXAMPLES
### 1.
INPUT: "Construction of a hydropower plant" 

Internal CoT:
    Sector: Water/Infrastructure.
    Mechanism: Adding a physical buffer (storage) to manage resource volatility, produces energy.
    Climate Link: Yes; helps water management (good) but increases dependency of energy on water (bad)
    Map: water_adcap (reservoir storage), food_adcap (irrigation), and infr_sens (inherent flood protection). 

OUTPUT:
```json
{
"adaptation_vectors": ["water_adcap", "food_adcap", "infr_sens"]
}
```

### 2.
INPUT: "establish vaccination clinics to combat measles." 

Internal CoT:
    Sector: Health.
    Mechanism: Adding clinical capacity.
    Climate Link: NO. Measles is a highly contagious virus, but not linked to climate-driven disease vector shifts (like Malaria or Cholera).

OUTPUT:
```json
{
"adaptation_vectors": []
}
```

### 3.
INPUT: "Upgrading a coastal city's drainage network" 

Internal CoT:
    Sector: Infrastructure
    Mechanism: Toughening physical components (drainage)
    Climate Link: Yes; addresses increased storm surge intensity
    Map: infr_sens (hardening the drainage system) Note: It also impacts habitat_sens by reducing local flooding disruption. 

OUTPUT:
```json
{
"adaptation_vectors": ["infr_sens", "habitat_sens"]
}
```

### 4.
INPUT: "General grant for climate adaptation and the building of a new school" 

Internal CoT:
    Sector: Infrastructure
    Mechanism: building a house
    Climate Link: Yes; more money for adaptation, but also No; education and building aren't inherently adaptation
    Map: other_vuln (unspecified funds) 

OUTPUT:
```json
{
"adaptation_vectors": ["other_vuln"]
}
```

### 5.
INPUT: "Aid grant for fisheries" 

Internal CoT:
    Sector: Ecosystems
    Mechanism: unknown
    Climate Link: unknown
    Map: nothing, too little information

OUTPUT:
```json
{
"adaptation_vectors": []
}
```

### 6.
INPUT: "Report on mangrove status and managemnt" 

Internal CoT:
    Sector: Ecosystems
    Mechanism: Information about ecosystems, impact flood protection
    Climate Link: changing ecosystems and flood hazard
    Map: general adaptation ecosystems vector (ecoys_sens, ecosys_adcap), flood protection (infr_sens, habitat_sens), primarily about infrastructure

OUTPUT:
```json
{
"adaptation_vectors": ["ecosys_sens", "ecosys_adacap", "infr_sens"]
}
```
