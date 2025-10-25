# Tumor Change Tracking from 3D Medical Scans

Authors: noe.topeza vincent.thong maxime.boy-arnould

## Project Objective

The goal of this project is to analyze and track changes in a brain tumor using two medical scans of the same patient taken at different dates.
This involves image registration, segmentation, and 3D visualization to observe tumor evolution over time.

## Team Contributions
| Task | Contributor(s) |
|------|----------------|
| Image Registration | Vincent |
| Segmentation | Noé |
| Analysis & Visualization (VTK) | Maxime, Noé, Vincent |

---

# Usage

Run the pipeline with default settings: ```python Pipeline.py ```

To specify custom inputs and seed: ``` python Pipeline.py file1 file2 seed ```

file1, file2 are input scans (NRRD format) and seed is seed value for segmentation

By default, the script runs on test images using a predefined segmentation seed.

--- 

# Technical Details
## Registration

The following optimizer parameters were used during experimentation: 
- Learning rate: 0.4 or 0.1

- Minimum step length: 0.001 or 0.01

- Iterations: 200 or 50

Our Best Result are with TranslationTransform

- The scans primarily required simple translations along the three axes.
- This transform provided the best metric performance and the simplest setup for 3D NRRD data (no centering needed).

### Tested Transforms

| Transform                  | Result / Issue                                                                   |
| -------------------------- | -------------------------------------------------------------------------------- |
| **BSplineTransform**       | Implementation error: `ComputeJacobianWithRespectToPosition not yet implemented` |
| **Similarity3DTransform**  | Very long computation times; poor metric performance                             |
| **AffineTransform**        | Fast but results similar to Similarity3D despite hyperparameter tuning           |
| **CompositeTransform**     | Tested but no improvement                                                        |
| **Rigid3DTransform**       | Required value matrices; results remained poor                                   |
| **VersorRigid3DTransform** | Easier to use but still underperformed                                           |


#### Similarity Metrics

- MattesMutualInformationImageToImageMetricv4
- MeanSquaresImageToImageMetricv4

#### Optimizers

- RegularStepGradientDescentOptimizerv4 (best results)
- GradientDescentOptimizerv4

#### Registration Pipeline

Implemented with ImageRegistrationMethodv4:

```python
registration.SetNumberOfLevels(1)
registration.SetShrinkFactorsPerLevel([2, 1, 1])
registration.SetSmoothingSigmasPerLevel([5, 1, 0])
```



These settings improved metric values significantly — from ~5800 down to ~1400 for the TranslationTransform.

## Segmentation

We used ITK’s ConnectedThresholdImageFilter algorithm for segmentation.
Although we wanted to test other segmentation methods, most ITK filters failed to process 3D images.

Note (by Noé): It would be helpful if ITK’s documentation specified which algorithms support 3D images.

## Visualization

For rendering, we used:

vtkPolyDataMapper + vtkContourFilter for surface modeling
→ produced smoother, more aesthetic results than vtkSmartVolumeMapper

The VTK filters were flexible and easy to chain for 3D image processing.
(Developed by Noé & Maxime)

## Results

Successfully segmented and visualized the main tumor in the right frontal lobe.

Observed clear size variations between the two scans.

Smaller white regions in the brain were ambiguous — possibly too small to confirm as tumors.

## Future Improvements

Add a visualization of the registration optimization process

Include detection of secondary tumors

Integrate 3D Slicer for advanced visualization and analysis

## Challenges and Limitations ( in 2023 ) 

- Limited ITK & VTK Documentation (2023) and Python examples

- Lack of clarity on rotation and translation parameters in transforms

- Several ITK functions not implemented in Python 

- Ambiguity in defining what qualifies as a tumor






--- 
FR VERSION
# Mini projet ITK/VTK : étude longitudinale de l'évolution d'une tumeur 

## Objectif du projet:

L'objectif de projet est de réaliser le suivi des changements d'une tumeur à partir de deux scans effectués sur un même patient à des dates différentes.

## Répartition des Réalisations
- Recalage: Vincent 
- Segmentation: Noé
- Analyse et Visualisation avec VTK: Maxime, Noé, Vincent

## Utilisation:
Lancer le fichier Pipeline.py sans argument le lancera par défaut sur les images de test, avec la seed par defaut pour la segmentation.
Pour modifier les inputs: `python Pipeline.py file1 file2 seed`

## Choix techniques:

### Recalage:

#### Transformation testés :  
Les paramètes de l'optimiseurs pour comparer les tests sont : Learning rate 4/10, Minimum Steplength 0.001/0.01, Iteration 200 ou 50.

- TranslationTransform: les images nécessitaient de simples translations selon les différents axes. De plus Les résultats étaient meilleurs selon les différentes metriques avec cette transformation. L'utilisation semblait aussi plus facile que les autres pour les scans nrrd 3D. ( il nécessitait pas de centrage)

- Autres transformations testées:
  - BSplineTransform : une erreur d'implémentation apparaît concernant l'implementation jacobienne(ComputeJacobianWithRespectToPosition not yet implemented)
  - Similarity 3D Transform: les temps de calcul étaient longs, et les résultats malgré la modification des paramètres n'étaientt pas probants avec les deux métriques utilisés.
  - AffineTransform : Temps d'execution rapide mais les résultats sont les même que Similarity3D malgrés le changement des hyperparamètres ou l'ajout de centrage.
  - CompositeTransform
  - Rigide3Dtransform : nécessite une matrice de valeurs, ayant testés plusieurs, nous n'avons pas de bons résultats.
  - VersorRigid3DTransform : plus simple à utiliser que le précédent mais toujours de mauvais résultats.


#### Métriques de similarité utilisés:
-   MattesMutualInformationImageToImageMetricv4
-   MeanSquaresImageToImageMetricv4
#### Optimiseur:
- RegularStepGradientDescentOptimizerv4 
- Autres :  GradientDescentOptimizerv4
#### Pipeline de recalage : ImageRegistrationMethodv4
-  registration.SetNumberOfLevels(1) :  l'augmentation du nombre de niveau diminue la metric value, la qualité du recalage, et sa vitesse.
-  SetShrinkFactorsPerLevel([2, 1, 1]) && registration.SetSmoothingSigmasPerLevel([5, 1, 0]): ont beaucoup amélioré la metric value
on passe de ~5800 à 1400 pour TranslationTransform.

### Segmentation:

On utilise l'algorythme de segmentation d'itk ConnectedThresholdImageFilter.
On aurait beaucoup aimer utiliser d'autre algo de segmentation mais tous les autres refusaient de fonctionner avec des images 3D. (Ce serais vraiment pratique que la documentation précise avec quelle nombre de dimensions les algos fonctionnent) - Par Noé


### Visualisation:
On utilise la modélisation vtkPolyDataMapper + vtkContourFilter, plus esthétique que vtkSmartVolumeMapper. Il est plutôt facile de manier les différents filtres de traitement d'image. - Par Noé et Maxime

## Résultats:

Nous avons bien réussi à segmenter et modéliser la principale tumeur dans le lobe frontale du côté droit, ainsi que son changement de taille.
Mais nous n'étions pas sûre que les autres tâches blanches présentes dans le cerveau étaient bien des tumeurs vu leurs faibles tailles.
Piste d'amélioration de ce projet : ajouter un moyen de visualiser l'optimisation du recalage ; ajouter les autres tumeurs, utiliser un 3DSlicer.

PS: Après quelque recherche, il semblerait que la tache noir soit simplement les tissu mort. Et que les taches blanches soit les tumeurs. Il serait bien de le précisier au préalable dans les consignes.

## Inconvénients et difficultés lors de ce projet:

- Le manque de documentation et d'exemples en python;
- le manque de clarté sur les paramètres rotation et translation des transformations;
- les fonctions qui sont pas implémentés;
- La précision de ce qui représente une tumeur ou non

