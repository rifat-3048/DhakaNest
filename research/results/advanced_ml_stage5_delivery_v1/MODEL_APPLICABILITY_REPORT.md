# Model Applicability Report

The synthetic inventory spans 12 of 68 training broad areas and 12 of 197 model micro categories. No unseen labels, but total variation (half L1 on category proportions) is .56447 and .90457. Median area shifts from 1,000 to 1,162.5 sq ft and rent from 17,000 to 22,500 BDT. Marginal range overlap cannot establish joint support. SMD uses difference from training mean divided by root mean sample variance across the two populations.

Production-linked synthetic rent assessments are not external targets. Neither training accuracy nor candidate test metrics validate economic reliability on these listings. Require independent observed prices and deployment-version evaluation before transfer claims.

feature | source | n | minimum | median | maximum | outside | smd
--- | --- | --- | --- | --- | --- | --- | ---
area_sqft | train | 10668 | 200 | 1,000.000 | 6300 | 0 | 0.000
area_sqft | synthetic | 2500 | 350.000 | 1,162.500 | 3,315.000 | 0 | 0.274
bedrooms | train | 10668 | 1 | 3.000 | 6 | 0 | 0.000
bedrooms | synthetic | 2500 | 1 | 2.000 | 6 | 0 | 0.145
bathrooms | train | 10668 | 1 | 2.000 | 8 | 0 | 0.000
bathrooms | synthetic | 2500 | 1 | 2.000 | 5 | 0 | -0.113
base_rent_bdt | train | 10668 | 5000 | 17,000.000 | 650000 | 0 | 0.000
base_rent_bdt | synthetic | 2500 | 6,000.000 | 22,500.000 | 198,000.000 | 0 | 0.259


### Circularity check
research/benchmark/phase3b/inventory.py calls backend/app/services/academic_inventory_service.py:236-244. The generator scales a preliminary estimate by 0.68, 0.82, 1, 1.20 or 1.35, rounds to BDT 500 with a BDT 1,000 floor, then reassesses. 2500/2500 archived asks match at least one such transformation of the stored prediction. Thus even exact apparent agreement would be circular. Missing synthetic fields: {'area_sqft': 0, 'bedrooms': 0, 'bathrooms': 0, 'broad_area': 0, 'model_micro_area': 0, 'asking_rent_bdt': 0}. No compatible historical property type or furnishing labels; synthetic counts alone: {'room': 310, 'apartment': 1490, 'house': 430, 'sublet': 270}; {'unfurnished': 833, 'semi_furnished': 834, 'furnished': 833}.
