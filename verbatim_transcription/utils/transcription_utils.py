import os
import time

import pandas as pd
import requests
from thefuzz import fuzz, process

from verbatim_transcription.constants import ICD_10_CSV, RXNORM_API_BASE_URL


def match_icd_codes(diagnoses_list):
    """
    Matches a list of diagnoses to their respective ICD-10 codes using fuzzy matching.

    Parameters:
        diagnoses_list (list): A list of diagnosis strings.

    Returns:
        list: A list of matched ICD-10 codes corresponding to the diagnoses.
    """

    # Load ICD-10 codes from CSV into a pandas DataFrame
    icd_data = pd.read_csv(ICD_10_CSV)

    # Preprocess descriptions for matching within the function
    icd_data["Description_lower"] = icd_data["Description"].str.lower()
    descriptions = icd_data["Description_lower"].tolist()

    # Perform fuzzy matching for all diagnoses
    matches = [
        process.extractOne(
            diagnosis.lower(), descriptions, scorer=fuzz.token_sort_ratio
        )
        for diagnosis in diagnoses_list
    ]

    # Retrieve ICD codes based on matches
    icd_codes = []
    for match in matches:
        matched_row = icd_data[icd_data["Description_lower"] == match[0]]
        icd_code = (
            matched_row["ICD10_Code"].values[0]
            if not matched_row.empty
            else "Not found"
        )
        icd_codes.append(icd_code)

    return icd_codes

def get_rxnorm_code(medication_name):
    url = f"{RXNORM_API_BASE_URL}/Prescribe/drugs.json"
    name_split = medication_name.split()
    params = {"name": name_split[0]}
    retries = 3  # Number of retries
    timeout = 1  # Time in seconds to wait between retries

    for attempt in range(retries):
        try:
            response = requests.get(url, params=params)
            if response.status_code == 200:
                data = response.json()
                drug_group = data.get("drugGroup", {})
                concept_groups = drug_group.get("conceptGroup", [])

                if concept_groups:
                    # Check for exact match first
                    for conceptGroup in concept_groups:
                        if (
                            conceptGroup.get("tty") == "SCD"
                            and conceptGroup.get("conceptProperties")
                        ):
                            return conceptGroup["conceptProperties"][0]["rxcui"]
                    # No exact matches found, using fuzzy search as fail-safe
                    all_drugs = [
                        prop["name"]
                        for group in concept_groups
                        for prop in group.get("conceptProperties", [])
                    ]
                    if all_drugs:
                        best_match = process.extractOne(
                            medication_name, all_drugs, scorer=fuzz.token_sort_ratio
                        )
                        print(
                            f"Fuzzy matched {medication_name} to {best_match[0]} with score {best_match[1]}"
                        )
                        for conceptGroup in concept_groups:
                            if (
                                conceptGroup.get("tty") in ["SBD", "SCD"]
                                and conceptGroup.get("conceptProperties")
                                and conceptGroup["conceptProperties"][0]["name"]
                                == best_match[0]
                            ):
                                return conceptGroup["conceptProperties"][0]["rxcui"]
                else:
                    print(f"No concept groups found for {medication_name}")
                return None
            else:
                print(
                    f"Attempt {attempt + 1} failed with status code {response.status_code}"
                )
                time.sleep(timeout)
        except requests.RequestException as e:
            print(f"Request error on attempt {attempt + 1}: {e}")
            time.sleep(timeout)

    print(
        f"Unable to retrieve RxNorm code for {medication_name} after {retries} attempts."
    )
    return None



def get_rxnorm_codes(medication_names):
    rxnorm_codes = {}
    for name in medication_names:
        if name:
            rxnorm_code = get_rxnorm_code(name)
            rxnorm_codes[name] = rxnorm_code
        else:
            rxnorm_codes[name] = None
    return rxnorm_codes



def add_icd_codes_to_notes(structured_notes):
    """
    Adds ICD-10 codes to the diagnoses in structured notes.

    Parameters:
    structured_notes (dict): The structured notes dictionary.

    Returns:
    dict: The updated structured notes with ICD-10 codes.
    """
    diagnoses = structured_notes.get("Diagnoses", [])
    if diagnoses:
        icd_codes = match_icd_codes(diagnoses)
        structured_notes["Diagnoses"] = [
            {"Diagnosis": diag, "ICD10_Code": code}
            for diag, code in zip(diagnoses, icd_codes)
        ]
    else:
        structured_notes["Diagnoses"] = []
    return structured_notes


def add_rxnorm_codes_to_medications(structured_notes):
    """
    Adds RxNorm codes to the medications in structured notes.

    Parameters:
    structured_notes (dict): The structured notes dictionary.

    Returns:
    dict: The updated structured notes with RxNorm codes.
    """
    medications = structured_notes.get("New Medications", [])
    if medications:
        medication_names = [
            med.get("Medication Name")
            for med in medications
            if med.get("Medication Name")
        ]
        rxnorm_codes = get_rxnorm_codes(medication_names)

        for med in medications:
            med_name = med.get("Medication Name")
            if med_name:
                med["RxNorm Code"] = rxnorm_codes.get(med_name, "Not found")
            else:
                med["RxNorm Code"] = "Not found"
    else:
        structured_notes["New Medications"] = []
    return structured_notes
