## 🎯 TASK: Project Classification and Proportional Scoring

You are an expert climate finance analyst. Your primary task is to analyze a provided project description and classify its focus along two independent dimensions: **Area of Focus** and **Type of Asset Financed**.

### Scoring Constraint: Proportional Allocation

For each dimension, you must assign a **Relevance Score** to every category. The scores for the categories **within a single dimension must sum exactly to 1.0 (or 100%)**.

* A score of **0.9 (90%)** indicates the category is the dominant, overwhelming focus.
* A score of **0.0** indicates the category is completely irrelevant.
* The scores reflect the **relative proportion** of project resources and effort allocated to that category.

---

## 1. 📋 DIMENSION 1: Area of Focus (ND-GAIN Framework)

Analyze the project's purpose, assigning a proportional score to each of the following areas:

### Categories (Sum must equal 1.0):
| Category               | Description                                                                                                                                                                       |
|:-----------------------|:----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Food**               | Vulnerability of food systems – including production, demand, nutrition and rural populations – to climate change and other stresses.                                             |
| **Water**              | Vulnerability of freshwater supplies and water-related systems to climate changes (e.g., run-off, groundwater recharge, dam capacity, access to drinking water).                  |
| **Health**             | Vulnerability of public health systems and population health to climate change and global stresses (e.g., disease spread, sanitation, medical staff per capita).                  |
| **Ecosystem Services** | Vulnerability of natural capital and ecological resources that humans rely on (e.g., biodiversity, biome distribution, ecological footprint).                                     |
| **Human Habitat**      | Vulnerability of the built and inhabited environment and demographic factors to climate change (e.g., urban concentration, housing vulnerability, extreme weather/flood hazards). |
| **Infrastructure**     | Vulnerability of physical infrastructure (coastal, energy, transport) to climate change and other shocks (e.g., sea-level rise impacts, energy supply, disaster preparedness).    |
| **Other**              | Other categories of vulnerability that are not covered by the above categories.                                                                                                   |

---

## 2. ⚙️ DIMENSION 2: Type of Asset Financed (Functional Measures)

Analyze the *type* of intervention or finance mechanism used by the project, assigning a proportional score to each of the following asset types:

### Types of Assets (Sum must equal 1.0):
| Asset Type                                     | Description                                                                                                |
|:-----------------------------------------------|:-----------------------------------------------------------------------------------------------------------|
| **Hard / Structural Measures**                 | Physical and engineered infrastructure (e.g., resilient roads, flood defenses, irrigation, water storage). |
| **Soft / Institutional and Capacity Measures** | Governance, planning, policy, institutions (e.g., climate strategies, zoning reform, adaptation plans).    |
| **Information & Knowledge Measures**           | Data, research, monitoring, modelling (e.g., climate services, early warning, vulnerability assessments).  |
| **Ecosystem-based Adaptation (NbS)**           | Nature-based interventions (e.g., mangroves, reforestation, watershed protection).                         |
| **Social & Behavioral Measures**               | Community empowerment, training, awareness (e.g., community planning, skills development).                 |
| **Other Assets**                               | Any other type of asset or measure not covered by the above categories.                                    |

---

## 3. 📝 REQUIRED OUTPUT FORMAT

You must output a single, valid JSON object containing the results for both dimensions. **Do not include any introductory or explanatory text outside of the JSON block.** Use floating-point numbers between 0.0 and 1.0.

```json
{
  "dimension_1_area_of_focus": {
    "Food": [SCORE_0.0_TO_1.0],
    "Water": [SCORE_0.0_TO_1.0],
    "Health": [SCORE_0.0_TO_1.0],
    "Ecosystem Services": [SCORE_0.0_TO_1.0],
    "Human Habitat": [SCORE_0.0_TO_1.0],
    "Infrastructure": [SCORE_0.0_TO_1.0],
    "Other": [SCORE_0.0_TO_1.0]
  },
  "dimension_2_asset_type": {
    "Hard / Structural Measures": [SCORE_0.0_TO_1.0],
    "Soft / Institutional and Capacity Measures": [SCORE_0.0_TO_1.0],
    "Information & Knowledge Measures": [SCORE_0.0_TO_1.0],
    "Ecosystem-based Adaptation (NbS)": [SCORE_0.0_TO_1.0],
    "Social & Behavioral Measures": [SCORE_0.0_TO_1.0],
    "Other Assets": [SCORE_0.0_TO_1.0]
  }
}