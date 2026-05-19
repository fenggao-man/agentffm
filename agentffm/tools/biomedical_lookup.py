import os
from collections import defaultdict
from typing import Optional, Tuple, Union

import requests
from langchain_community.utilities import GoogleSerperAPIWrapper


def search_web(query: str) -> str:
    """Search Google through Serper and return the text result."""
    search = GoogleSerperAPIWrapper(
        engine="google",
        serpapi_api_key=os.getenv("SERPER_API_KEY"),
    )
    return search.run(query)


def get_uniprot_ids_by_name(protein_name: str, num_ids: int = 1):
    """Return human UniProt IDs and recommended protein names for a protein name."""
    base_url = "https://rest.uniprot.org/uniprotkb/search"
    query = f"{protein_name} AND organism_id:9606"
    params = {
        "query": query,
        "format": "json",
        "size": num_ids,
    }

    try:
        response = requests.get(base_url, params=params)
        response.raise_for_status()
        data = response.json()

        if "results" not in data or len(data["results"]) == 0:
            return f"No UniProt IDs found for '{protein_name}'."

        records = []
        for item in data["results"]:
            accession = item.get("primaryAccession")
            description = item.get("proteinDescription", {})
            recommended = description.get("recommendedName", {})
            full_name = recommended.get("fullName", {}).get("value", "")
            if accession:
                records.append((accession, full_name))
        return records
    except requests.exceptions.RequestException as e:
        return f"API request failed: {str(e)}"


def fetch_uniprot_fasta_by_id(uniprot_id: str) -> Optional[str]:
    """Fetch FASTA text from UniProt by accession ID."""
    fasta_url = f"https://rest.uniprot.org/uniprotkb/{uniprot_id}.fasta"
    response = requests.get(fasta_url)
    if response.status_code == 200:
        return response.text
    print(f"Failed to fetch FASTA for {uniprot_id}. Status Code: {response.status_code}")
    return None


def get_drug_smiles_from_chembl(drug_name: str) -> Union[str, Tuple[None, None]]:
    """Return the first canonical SMILES found for a drug preferred name."""
    from chembl_webresource_client.new_client import new_client

    molecule = new_client.molecule
    mols = molecule.filter(pref_name__iexact=drug_name)

    matching_mols = defaultdict(list)
    for mol in mols:
        if "molecule_structures" in mol and mol["molecule_structures"]:
            matching_mols[mol["molecule_chembl_id"]].append(
                mol["molecule_structures"]["canonical_smiles"]
            )

    if not matching_mols:
        print(f"No SMILES found for {drug_name}.")
        return None, None

    anchor_chembl_id = list(matching_mols.keys())[0]
    return matching_mols[anchor_chembl_id][0]
