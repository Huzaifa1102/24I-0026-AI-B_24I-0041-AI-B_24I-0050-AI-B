# Data

## Master dataset (used by everything in Iteration 2)

- Release: **master_release_v1** (Kaggle dataset version 1, "Initial release", dated 2026-11-12)
- Source: https://www.kaggle.com/datasets/memoshine/lifeline-master-dataset
- Content: 75 groups, 3,622 cases (tier S 1,429, M 1,461, L 440, X 292), one CSV per table
- All 50 cases of our group (21-00 to 21-49) are in the release.

The CSVs (358 MB) are not committed. Download the dataset from Kaggle, unzip it into
`data/master/`, and check it:

```
python -m src.main verify
```

SHA-256 of every file, as published in the release's `CHECKSUMS.txt`:

```
9cd8989098ccac9c16d4f8031217fd298f88b9ca6dbb8c473e4a4b4c906038c4  cases.csv
e27c6a547ef08540c7505cf2d83a6504dd7892b0ea0fe7065e35a1ff33cd417b  claims.csv
bfd3b9906dda0a2cf8ca86bf393def994ac711448cda4af10898010139cf0af5  crates.csv
1a19567a1954e78953f6a8db054c68920fb865aaf5d0beb06e5dd2959ec16b78  drum_prices.csv
a7b54bb8e0788f62b8adac3016dc9c6145d90d6f77a0dfa7f6ac0d1202239f8a  incidents.csv
cf31a489b612347488dc3228681bff78e9b8ebccad40c95fac3b9bf9e3b2b1db  locations.csv
a77d0c6ded563d1de37ccaf46957ae3f8f10a83bb0f62d8166beabb7c2c7bf43  pipeline_dims.csv
711e9a203f1f59ca68150c21aefeb8d0d72abf76a4d73a29d9f15a768418399b  radio_log.csv
5f932b9d3a26a66cf80dd07ddec88a4da02d9d52cbcc449622f1baae084c6695  radio_patterns.csv
b1d15499ef0d2c4a37b96a17a159fd382da170857986448183ba836e89253cb6  radio_reports.csv
5b9efc02e0a7fd837dc692e96292ec027dbe6fbd29fc2b25c1f8e23019642990  rations.csv
e4fd1f44e82624db8f9f9fca6174ab12e0c968b77cebb25a9485359923f4ee0e  roads.csv
7c99286b9dcb18d91bd3eeda6ad9cdeb2c6d5fd7245c70deb2d77dfd8c3402ff  safety_planted.csv
b4bde6a7da3ed5238ab7497a8550b604d999c5e8b4768ca4a11905974a3aab50  safety_rules.csv
d35a7048f38263ac3e033dc4b1af465a6a4ae9432f57f6e6cb9d0f7ee32a06be  sensor_cover.csv
618f2b1729d28fc1b0cc6be48f2751647a0b952824ac7c3c6f1cb78b827f6a11  sensor_edges.csv
10216b7a961677203f450739008bfeb88bfdddadc520f34205024c3258868377  sites.csv
800954977ad88aaea46436508b8fc6a5e661864e06006432eb80aee1a3ffdcd2  tour.csv
6f1eca9277b3e0f6d23f9a284dccc50cea471c731d2ddfdeca2c296cf2f47646  waves.csv
b39320b612279c1b3e09ac68a7191a12b33dadb0682135b72b3334bdcc24f935  windows.csv
```

## Our samples

Section 4.3: a sample of N cases of a tier is the cases of that tier at positions
s mod 7, s mod 7 + 7, s mod 7 + 14, ... in master order. With s = 21 the positions
are 0, 7, 14, ..., which gives 205 tier-S, 209 tier-M, 63 tier-L and 42 tier-X cases.

## Iteration 1

`iteration1/` holds our Iteration 1 submission unchanged: `cases.xlsx`, the generator,
the validator with its test copies and report, and the approach note. Run its commands
from inside `data/iteration1/`.
