# Data Dictionary — Arizona NCES Public Schools (2024–25)

**Project:** K–12 Grant Operations Monitor  
**Source:** [National Center for Education Statistics (NCES) Common Core of Data, ElSi Table Generator](https://nces.ed.gov/ccd/elsi/tableGenerator.aspx)  
**Geographic scope:** Arizona public schools  
**Reporting year:** 2024–25 for selected school characteristics, enrollment and staffing; some NCES identifiers and state fields were exported as “Latest available year”  
**Processed file:** `data/processed/nces_az_schools_clean.csv`  
**Transformation:** `src/clean_nces.py`  
**Validation:** `src/validate_nces.py`  
**Milestone:** 01 — NCES reference-data ingestion, cleaning, validation and documentation  
**Dataset verification:** 2026-10-30 (against uploaded final cleaned CSV)

## Dataset overview

- **Grain:** One row per 12-digit NCES school ID in this extract; includes open, inactive, new, future and reopened status records.
- **Dimensions:** 2,577 rows × 18 columns after excluding four NCES explanatory footer rows from 2,581 imported rows.
- **Identifiers:** 2,577 unique `school_id` values; 2,520 distinct `school_name` values. **Do not use school names as keys.**
- **Agencies:** 683 distinct agency IDs and 683 distinct agency names. Validation confirmed that each agency ID corresponds to one exact agency name and each exact agency name corresponds to one agency ID **within this extract**; this does not verify the names against the official NCES directory.
- **Geography:** 1 state, 15 counties and 198 standardized city/community labels.
- **Scope limitation:** This is school-reference and operations-baseline information. It **does not** contain grant award amounts, expenditures, grant compliance outcomes or Title I participation status. Any later grant operations records must be added separately and clearly marked as synthetic if simulated.

## Column-level dictionary

| Column | Definition | Pandas dtype | Proposed BigQuery type | Nulls | Distinct non-null |
| --- | --- | --- | --- | --- | --- |
| `school_name` | NCES-exported school name (leading/trailing and repeated internal whitespace normalized); not unique across rows. | `object` | STRING | 0 (0.00%) | 2,520 |
| `state` | State of the school location; standardized to `Arizona`. | `object` | STRING | 0 (0.00%) | 1 |
| `school_id` | 12-digit NCES school identifier; unique primary-key candidate. | `object` (text) | STRING | 0 (0.00%) | 2,577 |
| `agency_name` | NCES-exported reporting/administrative agency name (whitespace normalized). | `object` | STRING | 0 (0.00%) | 683 |
| `agency_id` | 7-digit NCES agency identifier; many schools share one agency ID. | `object` (text) | STRING | 0 (0.00%) | 683 |
| `county` | County of school location; canonical names include “County”. | `object` | STRING | 0 (0.00%) | 15 |
| `city` | Location city or community, normalized for capitalization and known abbreviations. | `object` | STRING | 0 (0.00%) | 198 |
| `school_type` | NCES school-type coded label. | `object` | STRING | 0 (0.00%) | 4 |
| `updated_status` | NCES updated operational-status coded label. | `object` | STRING | 0 (0.00%) | 5 |
| `charter_school` | NCES charter designation (coded Yes or No). | `object` | STRING | 0 (0.00%) | 2 |
| `locale` | NCES urban-centric locale category (number + descriptive label). | `object` | STRING | 0 (0.00%) | 11 |
| `school_level` | NCES school-level classification. | `object` | STRING | 0 (0.00%) | 7 |
| `lowest_grade` | Lowest grade offered; null when not applicable. | `object` | STRING | 145 (5.63%) | 13 |
| `highest_grade` | Highest grade offered; null when not applicable. | `object` | STRING | 145 (5.63%) | 13 |
| `total_students` | Total students across grades excluding adult education (AE); whole-number enrollment, nullable. | `Int64` in cleaning script | INT64 | 148 (5.74%) | 981 |
| `fte_teachers` | Teachers measured as full-time equivalents; fractional values have meaning. | `float64` | FLOAT64 | 598 (23.21%) | 836 |
| `enrollment_data_status` | Derived from NCES symbol to explain reported/unavailable enrollment. | `object` | STRING | 0 (0.00%) | 3 |
| `teacher_data_status` | Derived from NCES symbol to explain reported/unavailable FTE. | `object` | STRING | 0 (0.00%) | 4 |


**Type notes:** `src/clean_nces.py` reads source columns as text (`dtype=str`, typically pandas `object`) to protect IDs; its Step 12 explicitly casts `total_students` to pandas nullable integer `Int64`. The final CSV therefore contains `301`, not `301.0`, while missing enrollment remains blank. **CSV does not retain pandas data types:** if you reopen it using `pd.read_csv()` with default inference, enrollment may again appear as `float64` because of blanks, and numeric IDs could lose leading zeros. On re-read, specify `dtype={"school_id": "string", "agency_id": "string"}` and `dtype`/conversion for enrollment as needed. Recommended BigQuery schema: `total_students` **INT64**, `fte_teachers` **FLOAT64**, and both IDs **STRING**. Do not round fractional FTE. Categories are stored as source-code-plus-label text, not numeric codes; BigQuery `STRING` is appropriate.  

**Distinct-value conventions:** distinct counts in the dictionary exclude nulls; numeric cardinalities are 981 reported student-enrollment values and 836 reported teacher-FTE values. These are counts of different numeric values, not counts of schools reporting data.

## Reproducible script order and checkpoint

Run commands **from the repository root**, where `src/` and `data/` are siblings:

```bash
# 1. Optional: explore a newly downloaded raw file / investigate source values
python src/inspect_nces.py

# 2. Required: rebuild processed data from the untouched raw NCES CSV
python src/clean_nces.py

# 3. Required: validate the newly rebuilt processed file and export review reports
python src/validate_nces.py
```

**Routine rerun:** run only **clean → validate** (steps 2–3). Do not validate an older processed CSV after changing the cleaner. The scripts are currently run manually; they are not yet an orchestrated production gatekeeper or quarantine pipeline. After validation passes, use `data/processed/nces_az_schools_clean.csv` for BigQuery import.

**Current milestone checkpoint:** 2,577 rows × 18 columns; 2,577 unique school IDs; 683 agency IDs; 2,520 distinct school names; 15 counties; 198 standardized city labels. All reported student-enrollment values are whole numbers; **292** rows have a reported enrollment of zero (do not treat zero as missing). Teacher FTE has **1,054** rows with fractional non-null values; these must retain decimal precision. The final CSV's enrollment values are numerically identical to the previous version; only its textual number formatting was changed.

**Preserve coded source categories:** `1-Open`, `1-Regular school`, `11-City: Large`, and `not_applicable` retain original semantics. Do not strip numeric classification codes or replace underscores in stored analysis fields solely for appearance. Use presentation labels in a SQL view or dashboard if desired; retain source categories as traceable reference values.

## Allowable values and observed distributions

Counts include **all operational statuses**, not only schools marked open. Values shown here are the labels present in the cleaned dataset, not a general nationwide NCES codebook.

### Operational status (`updated_status`)

| Value | School records |
| --- | --- |
| `1-Open` | 2,407 |
| `6-Inactive` | 140 |
| `3-New` | 24 |
| `7-Future` | 5 |
| `8-Reopened` | 1 |


### Charter status (`charter_school`)

| Value | School records |
| --- | --- |
| `2-No` | 1,957 |
| `1-Yes` | 620 |


### School type (`school_type`)

| Value | School records |
| --- | --- |
| `1-Regular school` | 2,054 |
| `3-Career and Technical School` | 305 |
| `4-Alternative Education School` | 176 |
| `2-Special education school` | 42 |


### School level (`school_level`)

| Value | School records |
| --- | --- |
| `Elementary` | 1,221 |
| `High` | 783 |
| `Middle` | 217 |
| `Other` | 160 |
| `Not Reported` | 145 |
| `Prekindergarten` | 50 |
| `Secondary` | 1 |


### Locale (`locale`)

| Value | School records |
| --- | --- |
| `11-City: Large` | 1,070 |
| `21-Suburb: Large` | 418 |
| `41-Rural: Fringe` | 220 |
| `43-Rural: Remote` | 204 |
| `12-City: Mid-size` | 158 |
| `13-City: Small` | 129 |
| `33-Town: Remote` | 107 |
| `42-Rural: Distant` | 101 |
| `32-Town: Distant` | 80 |
| `31-Town: Fringe` | 57 |
| `23-Suburb: Small` | 33 |


### Enrollment reporting status (`enrollment_data_status`)

| Value | School records |
| --- | --- |
| `reported` | 2,429 |
| `not_applicable` | 145 |
| `quality_flagged` | 3 |


### Teacher FTE reporting status (`teacher_data_status`)

| Value | School records |
| --- | --- |
| `reported` | 1,979 |
| `missing` | 451 |
| `not_applicable` | 145 |
| `quality_flagged` | 2 |


### Grade span (`lowest_grade`, `highest_grade`)

| Grade | Lowest-grade records | Highest-grade records |
| --- | --- | --- |
| Prekindergarten | 857 | 50 |
| Kindergarten | 557 | 3 |
| 1st Grade | 2 | 0 |
| 2nd Grade | 6 | 11 |
| 3rd Grade | 11 | 13 |
| 4th Grade | 26 | 21 |
| 5th Grade | 47 | 207 |
| 6th Grade | 155 | 383 |
| 7th Grade | 126 | 7 |
| 8th Grade | 25 | 784 |
| 9th Grade | 600 | 15 |
| 10th Grade | 19 | 6 |
| 11th Grade | 1 | 2 |
| 12th Grade | 0 | 930 |
| *NULL* | 145 | 145 |


The 13 distinct categories in each grade column count only non-null values; the sets differ. Null grade bounds correspond to the `†` source code after cleaning and should not be interpreted as a grade of zero.

### Geographic categories

**State:** `Arizona` — 2,577 records.

**Counties (all 15):**

| Value | School records |
| --- | --- |
| `Maricopa County` | 1,347 |
| `Pima County` | 395 |
| `Pinal County` | 150 |
| `Yavapai County` | 106 |
| `Yuma County` | 89 |
| `Cochise County` | 86 |
| `Navajo County` | 79 |
| `Mohave County` | 77 |
| `Coconino County` | 72 |
| `Apache County` | 52 |
| `Gila County` | 38 |
| `Graham County` | 32 |
| `Santa Cruz County` | 31 |
| `La Paz County` | 14 |
| `Greenlee County` | 9 |


**Cities/communities:** 198 distinct standardized labels. Ten most frequent: **Phoenix** (474), **Tucson** (334), **Mesa** (165), **Glendale** (102), **Gilbert** (82), **Chandler** (76), **Scottsdale** (63), **Tempe** (59), **Yuma** (57), **Peoria** (51). The complete list with counts appears in [Appendix A](#appendix-a-all-198-citycommunity-labels).

## Missing-data and quality conventions

The NCES export used special marks rather than numeric values. Cleaning converted those symbols to nulls for numeric analysis and created parallel reporting-status fields:

| NCES source mark | Meaning | Normalized status |
| --- | --- | --- |
| `†` | Not applicable | `not_applicable` |
| `–` | Data missing | `missing` |
| `‡` | Does not meet NCES data-quality standards | `quality_flagged` |
| Numeric value | Usable reported number | `reported` |


**Null versus valid zero:** `total_students = 0` is a reported numeric value, not an NCES missing-data symbol. Do not automatically impute or drop it without defining the intended analytical cohort. 

**Null summary:** `fte_teachers`: 598 (23.21%); `total_students`: 148 (5.74%); `lowest_grade`: 145 (5.63%); `highest_grade`: 145 (5.63%). All other fields: 0 recorded nulls. Zero should never be substituted for unavailable data.

**Operational-status perspective:** Of 2,407 `1-Open` records, 443 have null teacher FTE values (18.4%) and 3 have null enrollment values. Teacher missingness is not evenly distributed: for open schools, it is 5.3% among charters (30 of 562) and 22.4% among noncharters (413 of 1,845). This describes data availability, **not** actual teacher shortages or evidence of poorer reporting practices. Analysis of staffing totals or student/teacher ratios must explicitly disclose available-case coverage and avoid claiming statewide completeness.

## School and agency name quality review

The cleaned extract preserves NCES-exported spelling/capitalization of school and agency names while trimming whitespace and collapsing repeated internal whitespace to single spaces. The most recent validation reported **zero records with repeated internal whitespace**, compared with **47 flagged records before this correction**. No rows or identifiers were removed during whitespace normalization.

- `school_name`: **2,520 distinct names** across **2,577 distinct school IDs**. **50** school-name labels appear in more than one record, covering **107 school records**. Many are legitimate same-name schools in different districts; `school_name` is not a unique key.
- `agency_id` and `agency_name`: **683 distinct ID/name pairs**; one-to-one correspondence of each exact ID/name label was confirmed in this extract. Agency IDs are **not** unique at the school-record level.
- Four repeated-school-name groups share the same agency ID: **Arizona Conservatory for Arts and Academics** (two Phoenix records), **Cambridge Academy East** (Mesa and Queen Creek), **Montessori Schoolhouse** (two Tucson records), and **Student Choice High School** (Tempe and Peoria). They have separate school IDs and were retained pending any record-level NCES review.

**Name-quality exceptions pending source verification:**

- **Possible truncation:** Several school labels end mid-word, such as `ARIZONA CONSERVATORY FOR ARTS AND ACADEMICS ELEMENTARY SCHOO`, `INDIAN OASIS INTERMEDIATE SCHOOL TO BABOQUIVARI MIDDLE SCHOO`, and `KAIZEN EDUCATION FOUNDATION DBA SOUTH POINTE ELEMENTARY SCHO`. Some agency labels also appear cut off before their parenthetical agency codes. These are observed in the NCES ElSi export; **do not infer or append missing characters** without an authoritative lookup.
- **Unexpected punctuation:** Five distinct `LEGACY TRADITIONAL SCHOOL ? ...` names contain a literal question mark. These may be export or source-label artifacts and have **not** been automatically replaced with a dash.
- **Possible location inconsistency:** `APACHE ELEMENTARY SCHOOL` (NCES school ID `040075000039`) is listed with `Cochise County` and `Apache Junction` in the exported data. Treat that combination as **unverified** rather than silently correcting it.

The validation script exports searchable review files to `data/validation/`:

| File | Purpose |
| --- | --- |
| `unique_school_names.csv` | Distinct school names with number of school records per name |
| `unique_agencies.csv` | Distinct agency ID/name pairs with record counts |
| `repeated_school_names.csv` | All school records whose school name appears more than once, including school/agency IDs and location |
| `name_format_review.csv` | Records with repeated whitespace (currently zero; file contains just a header) |

These checks establish **internal structure and consistency**, not independently confirmed official names, current school existence, or factual location accuracy. The remaining suspected truncations/encoding issues are **documented review items**, not blockers for school-ID-based joins.

## Quality checks already passed

- Unique, valid, non-null 12-digit `school_id` values (2,577 of 2,577).
- Every state value standardized to `Arizona`; 15 counties and 198 city/community labels.
- Geographic aliases/casing corrected for a documented list (e.g., `PHOENIX` → `Phoenix`, `SAN TAN VLY` → `San Tan Valley`, `St Johns` → `St. Johns`).
- No remaining NCES special symbols in the processed dataset.
- Both numeric fields contain no negative non-null values.
- Reporting-status fields are consistent with whether corresponding numeric values are null/non-null.
- The four explanatory footer rows have been excluded; original raw CSV remains unchanged.
- No repeated internal whitespace remains in `school_name` or `agency_name` after normalization.
- Within this extract, agency IDs and exact agency-name labels map one-to-one in both directions; review lists for duplicate school names are exported.

## Recommended analytical use

- **Primary key:** `school_id` (not `school_name`). Agency linkage uses `agency_id` (many school rows per agency).
- **Recommended default cohort for currently operating school summaries:** `updated_status = '1-Open'`; state the filter whenever reporting counts or rates.
- **Student totals:** filter to `enrollment_data_status = 'reported'` and state how many schools contribute.
- **Teacher/staffing metrics:** filter to `teacher_data_status = 'reported'` and show data coverage alongside the estimate. For ratios, use both reported values and require `fte_teachers > 0`.
- **Categorical aggregations:** use standardized `city`, `county`, `school_type`, `school_level` and `locale`; note cities include communities that may not be incorporated municipalities.
- **Grant operations model:** keep real NCES identifiers and characteristics separate from any synthetic funding, expenditure or compliance records.

## BigQuery import checklist (first SQL milestone)

1. Upload the **processed** file, not the original ElSi export. Use an explicit schema instead of relying on automatic type inference.
2. Specify `school_id STRING`, `agency_id STRING`, `total_students INT64`, `fte_teachers FLOAT64`; all remaining fields are `STRING`.
3. Verify **2,577** rows, **2,577** distinct school IDs, and zero duplicate school IDs after import.
4. Recheck null counts for enrollment (**148**), teacher FTE (**598**), and grade bounds (**145 each**).
5. Compare a few known IDs, including leading zeros, and confirm the source categorical codes were not simplified during import.
6. For most operational summaries start with `updated_status = '1-Open'` (**2,407 records**) and label the denominator.

## Data provenance and maintenance

Re-create this file by rerunning `src/clean_nces.py` against the unchanged NCES ElSi CSV, then run `src/validate_nces.py`. The counts and fixed assertions (2,577 records, 198 cities) describe the **current extract** and should be revisited if the source year or fields change. The extract includes columns explicitly marked 2024–25 and identification fields marked “Latest available year”; those latter fields were not independently year-validated.

## Appendix A: All 198 city/community labels

<details>
<summary>Expand alphabetized list of city labels and their counts</summary>


| Standardized city/community label | School records |
| --- | --- |
| Aguila | 2 |
| Ajo | 3 |
| Alpine | 1 |
| Amado | 2 |
| Anthem | 8 |
| Apache Junction | 14 |
| Arizona City | 1 |
| Arlington | 1 |
| Ash Fork | 4 |
| Avondale | 34 |
| Bagdad | 5 |
| Bapchule | 1 |
| Beaver Dam | 2 |
| Benson | 6 |
| Bisbee | 8 |
| Black Canyon City | 1 |
| Blue | 1 |
| Bouse | 1 |
| Bowie | 3 |
| Buckeye | 38 |
| Bullhead City | 14 |
| Bylas | 3 |
| Camp Verde | 7 |
| Casa Grande | 30 |
| Cave Creek | 4 |
| Chandler | 76 |
| Chinle | 8 |
| Chino Valley | 7 |
| Clarkdale | 2 |
| Cochise | 1 |
| Colorado City | 5 |
| Concho | 1 |
| Congress | 1 |
| Coolidge | 14 |
| Cornville | 2 |
| Corona de Tucson | 3 |
| Cottonwood | 14 |
| Crown King | 1 |
| Dateland | 1 |
| Desert Hills | 1 |
| Dewey-Humboldt | 2 |
| Dolan Springs | 1 |
| Douglas | 17 |
| Duncan | 4 |
| Eagar | 5 |
| Ehrenberg | 1 |
| El Mirage | 7 |
| Elfrida | 3 |
| Elgin | 1 |
| Eloy | 9 |
| Flagstaff | 40 |
| Florence | 10 |
| Fort Defiance | 6 |
| Fort Huachuca | 3 |
| Fort Mohave | 5 |
| Fort Thomas | 3 |
| Fountain Hills | 8 |
| Fredonia | 4 |
| Gadsden | 1 |
| Ganado | 5 |
| Gila Bend | 4 |
| Gilbert | 82 |
| Glendale | 102 |
| Globe | 7 |
| Golden Valley | 1 |
| Goodyear | 28 |
| Grand Canyon | 1 |
| Grand Canyon Village | 2 |
| Green Valley | 3 |
| Guadalupe | 1 |
| Heber | 4 |
| Heber-Overgaard | 1 |
| Hereford | 2 |
| Holbrook | 9 |
| Huachuca City | 1 |
| Indian Wells | 2 |
| Jeddito | 1 |
| Joseph City | 4 |
| Kayenta | 6 |
| Keams Canyon | 1 |
| Kearny | 3 |
| Kingman | 20 |
| Kirkland | 1 |
| Lake Havasu City | 16 |
| Lakeside | 6 |
| Laveen | 15 |
| Litchfield Park | 12 |
| Mammoth | 1 |
| Many Farms | 1 |
| Marana | 11 |
| Maricopa | 22 |
| Mayer | 4 |
| McNary | 1 |
| McNeal | 2 |
| Mesa | 165 |
| Miami | 6 |
| Moccasin | 1 |
| Mohave Valley | 5 |
| Morenci | 4 |
| Morristown | 1 |
| Naco | 1 |
| Nogales | 18 |
| Oracle | 1 |
| Oro Valley | 9 |
| Page | 11 |
| Palo Verde | 1 |
| Paradise Valley | 3 |
| Parker | 8 |
| Parks | 1 |
| Patagonia | 4 |
| Paulden | 1 |
| Payson | 8 |
| Peach Springs | 4 |
| Pearce | 2 |
| Peeples Valley | 1 |
| Peoria | 51 |
| Peridot | 2 |
| Phoenix | 474 |
| Picacho | 1 |
| Pima | 7 |
| Pine | 1 |
| Pinon | 5 |
| Pirtleville | 1 |
| Pomerene | 1 |
| Prescott | 20 |
| Prescott Valley | 22 |
| Quartzsite | 1 |
| Queen Creek | 40 |
| Red Rock | 1 |
| Red Valley | 1 |
| Rimrock | 1 |
| Rio Rico | 7 |
| Rock Point | 1 |
| Roll | 1 |
| Round Rock | 1 |
| Sacaton | 2 |
| Safford | 10 |
| Sahuarita | 13 |
| Saint David | 3 |
| Salome | 2 |
| San Carlos | 6 |
| San Luis | 14 |
| San Manuel | 5 |
| San Simon | 2 |
| San Tan Valley | 22 |
| Sanders | 5 |
| Sasabe | 1 |
| Scottsdale | 63 |
| Sedona | 6 |
| Seligman | 3 |
| Sells | 5 |
| Sentinel | 1 |
| Shonto | 2 |
| Show Low | 14 |
| Sierra Vista | 21 |
| Skull Valley | 1 |
| Snowflake | 9 |
| Solomon | 1 |
| Somerton | 11 |
| Springerville | 1 |
| St. Johns | 6 |
| Stanfield | 1 |
| Sun City | 2 |
| Sun Lakes | 1 |
| Superior | 5 |
| Surprise | 36 |
| Taylor | 2 |
| Teec Nos Pos | 5 |
| Tempe | 59 |
| Thatcher | 7 |
| Tolleson | 17 |
| Tombstone | 3 |
| Tonopah | 6 |
| Tonto Basin | 1 |
| Topawa | 3 |
| Topock | 1 |
| Tsaile | 1 |
| Tuba City | 8 |
| Tucson | 334 |
| Vail | 8 |
| Vernon | 1 |
| Waddell | 4 |
| Wellton | 4 |
| Wenden | 1 |
| White Cone | 1 |
| Whiteriver | 6 |
| Wickenburg | 5 |
| Wikieup | 1 |
| Willcox | 6 |
| Williams | 5 |
| Window Rock | 2 |
| Winkelman | 4 |
| Winslow | 7 |
| Wittmann | 3 |
| Young | 2 |
| Youngtown | 1 |
| Yucca | 1 |
| Yuma | 57 |


</details>

