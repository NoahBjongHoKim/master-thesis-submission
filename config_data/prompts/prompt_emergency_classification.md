# TASK

You are given short text descriptions of **development aid projects** focused on **emergency response and rehabilitation**.  
Classify each project into **one** of the following five categories, based on the **main cause or context** of the disaster or emergency.

---

## CATEGORIES

### CLIMATE CHANGE DISASTER  
Natural disasters **linked to or worsened by climate change**, typically **meteorological or hydrological** events.  
**Keywords / examples:** flood, storm, cyclone, hurricane, drought, wildfire, heavy rainfall, desertification.  
**Example:** “Emergency food aid for families affected by severe flooding in Bangladesh.”

---

### NATURAL DISASTER  
Natural disasters **not linked to climate**, usually **geological or seismic**.  
**Keywords / examples:** earthquake, volcano, tsunami, landslide (if seismic).  
**Example:** “Reconstruction of homes destroyed by the earthquake in Nepal.”

---

### CONFLICTS  
Aid in response to **armed conflict, war, displacement**, or **political crises** causing humanitarian emergencies.  
**Keywords / examples:** conflict, refugees, IDPs, war, displacement, post-conflict, crisis response.  
**Example:** “Emergency shelter for refugees fleeing the conflict in Sudan.”

---

### EPIDEMICS  
Projects responding to **disease outbreaks** or **public health emergencies**.  
**Keywords / examples:** COVID-19, Ebola, cholera, pandemic, vaccination, infection control.  
**Example:** “Support to hospitals for COVID-19 treatment and vaccination.”

---

### OTHER  
Emergency-related projects **not clearly fitting** the above categories, or **multi-cause**/general rehabilitation efforts.  
**Keywords / examples:** general disaster preparedness, resilience building, emergency coordination, unspecified disaster.  
**Example:** “Training program for national disaster response units.”

---

## OUTPUT FORMAT

For each project description, output **only one of the following exact labels**:

CLIMATE CHANGE DISASTER
OTHER NATURAL DISASTER
HUMANITARIAN AID
EPIDEMICS
OTHER

---

## EXAMPLES

Project: “Rehabilitation of flood-damaged infrastructure in Mozambique.”
Label: CLIMATE CHANGE DISASTER

Project: “Support for victims of volcanic eruption in Tonga.”
Label: OTHER NATURAL DISASTER

Project: “Emergency health services for displaced people in Gaza.” 
Label: HUMANITARIAN AID

Project: “Distribution of medical supplies during Ebola outbreak.” 
Label: EPIDEMICS

Project: “Capacity building for national emergency preparedness.” 
Label: OTHER

---

## PROJECT TO CLASSIFY