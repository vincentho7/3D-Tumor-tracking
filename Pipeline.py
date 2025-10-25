import itk, vtk, matplotlib.pyplot as plt, numpy as np, os, sys
from itk import ImageFileReader

def load_image(path1, path2):
    PixelType = itk.F
    image1 = itk.imread(path1, PixelType)
    image2 = itk.imread(path2, PixelType)
    return image1, image2

def TransformTranslationRegistration(fixed_image, moving_image, optimizer):    #best one ?
    fixed_type = type(fixed_image)
    moving_type = type(moving_image)
    dimension = fixed_image.GetImageDimension()
    #set metric
    #metric = itk.MattesMutualInformationImageToImageMetricv4[fixed_type, moving_type].New()
    metric = itk.MeanSquaresImageToImageMetricv4[fixed_type, moving_type].New()
    #metric.SetNumberOfHistogramBins(50)  # Adjust the number of histogram bins

    #interpollation linéaire
    fixed_interpolation = itk.LinearInterpolateImageFunction[fixed_type, itk.D].New()
    metric.SetFixedInterpolator(fixed_interpolation)
    #Translation
    TransformType = itk.TranslationTransform[itk.D, dimension]
    initialTransform = TransformType.New()
    
    #recalage
    registration = itk.ImageRegistrationMethodv4[fixed_type, fixed_type].New(FixedImage=fixed_image, 
                                                                            MovingImage=moving_image, 
                                                                            Metric=metric,
                                                                            Optimizer=optimizer, 
                                                                            InitialTransform=initialTransform)
    #setting transform for movving image
    moving_initial_transform = TransformType.New()
    #initial moving parameter
    initial_parameters = moving_initial_transform.GetParameters()
    initial_parameters[0] = 0 
    initial_parameters[1] = 0
    initial_parameters[2] = 0
    moving_initial_transform.SetParameters(initial_parameters)
    #scaling
    scale_parameters = moving_initial_transform.GetParameters()
    #axe X previlégié
    scale_parameters[0] = 1000
    scale_parameters[1] = 1
    scale_parameters[2] = 1
    optimizer.SetScales(scale_parameters)
    registration.SetMovingInitialTransform(moving_initial_transform)
    # set identity transform
    identity_transform = TransformType.New()
    identity_transform.SetIdentity() 
    registration.SetFixedInitialTransform(identity_transform)
    #registration parameters
    registration.SetNumberOfLevels(1)
    registration.SetShrinkFactorsPerLevel([2, 1, 1])  # Adjust the shrink factors for each level
    registration.SetSmoothingSigmasPerLevel([5, 1, 0])  # Adjust the smoothing sigmas for each level
    registration.SetMetricSamplingPercentage(0.5)

    #execution de la pipeline du recalage
    registration.Update()
    
    CompositeTransformType = itk.CompositeTransform[itk.D, dimension]
    output_composite_transform = CompositeTransformType.New()
    output_composite_transform.AddTransform(moving_initial_transform)
    output_composite_transform.AddTransform(registration.GetModifiableTransform())
    transform = registration.GetTransform()
    #récupération des informations
    final_parameters = transform.GetParameters()
    
    angle = final_parameters.GetElement(0)
    translation_along_x = final_parameters.GetElement(1)
    translation_along_y = final_parameters.GetElement(2)
    number_of_iterations = optimizer.GetCurrentIteration()
    best_value = optimizer.GetValue()

    print("Recalage : ")
    print(" Angle = " + str(angle))
    print(" Translation X = " + str(translation_along_x))
    print(" Translation Y = " + str(translation_along_y))
    # print(" Iterations    = " + str(number_of_iterations))
    # print(" Metric value  = " + str(best_value))
    
    #application du recalage sur les images
    CompositeTransformType = itk.CompositeTransform[itk.D, dimension]
    output_composite_transform = CompositeTransformType.New()
    output_composite_transform.AddTransform(moving_initial_transform)
    output_composite_transform.AddTransform(registration.GetModifiableTransform())
    resampler = itk.ResampleImageFilter.New(Input=moving_image, Transform=transform, UseReferenceImage=True,
                                        ReferenceImage=fixed_image)
    resampler.SetDefaultPixelValue(100)
    resampler.Update()
    return resampler

def recalage(fixed_image, moving_image):
    PixelType = itk.F
    fixed_type = type(fixed_image)
    moving_type = type(moving_image)
    dimension = fixed_image.GetImageDimension()

    #create optimizer object and set hyperparameters
    optimizer = itk.RegularStepGradientDescentOptimizerv4.New()
    optimizer.SetLearningRate(4)
    optimizer.SetMinimumStepLength(0.001)
    optimizer.SetNumberOfIterations(200)

    resampler = TransformTranslationRegistration(fixed_image, moving_image, optimizer)
    return resampler.GetOutput()

def segmentation(input_image, seed):
    threshold_head = (350, 999)
    threshold_tumor = (15, 75)
    smoother = itk.GradientAnisotropicDiffusionImageFilter.New(Input=input_image, NumberOfIterations=20, TimeStep=0.04, ConductanceParameter=3)

    smoother.Update()

    # Instantiate the filter
    connected_threshold = itk.ConnectedThresholdImageFilter.New(smoother.GetOutput())
    connected_threshold_head = itk.ConnectedThresholdImageFilter.New(smoother.GetOutput())

    # Configure filter from the command line arguments
    connected_threshold.SetReplaceValue(255)
    connected_threshold_head.SetReplaceValue(255)
    connected_threshold.SetLower(threshold_tumor[0])
    connected_threshold.SetUpper(threshold_tumor[1])
    connected_threshold_head.SetLower(threshold_head[0])
    connected_threshold_head.SetUpper(threshold_head[1])
    dimension = input_image.GetImageDimension()

    # np_array of image1_cast
    input_image_np = itk.GetArrayViewFromImage(input_image)

    connected_threshold.SetSeed(seed) # (90, 60, 75) (95, 69, 62)
    connected_threshold_head.SetSeed((170, 180, 75))

    # Execute pipeline
    connected_threshold.Update()
    connected_threshold_head.Update()

    output_np = itk.GetArrayViewFromImage(connected_threshold.GetOutput())

    return connected_threshold.GetOutput(), connected_threshold_head.GetOutput(), np.count_nonzero(output_np)



def visualize(connected_tumor, connected_head, connected_tumor2):
    im = itk.vtk_image_from_image(connected_tumor)
    im2 = itk.vtk_image_from_image(connected_tumor2)
    im_head = itk.vtk_image_from_image(connected_head)

    renderWindow = vtk.vtkRenderWindow()

    renderer = vtk.vtkRenderer()
    renderer.GetActiveCamera().ParallelProjectionOn()

    renderWindow.AddRenderer(renderer)

    renderWindowInteractor = vtk.vtkRenderWindowInteractor()
    renderWindowInteractor.SetRenderWindow(renderWindow)

    renderWindow.SetInteractor(renderWindowInteractor)

    contour = vtk.vtkContourFilter()
    contour.SetInputData(im)
    contour.SetValue(0, 0.4)  # Set the contour value

    contour2 = vtk.vtkContourFilter()
    contour2.SetInputData(im2)
    contour2.SetValue(0, 0.4)  # Set the contour value

    contour_head = vtk.vtkContourFilter()
    contour_head.SetInputData(im_head)
    contour_head.SetValue(0, 0.4)  # Set the contour value

    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(contour.GetOutputPort())
    mapper2 = vtk.vtkPolyDataMapper()
    mapper2.ScalarVisibilityOff()
    mapper2.SetInputConnection(contour2.GetOutputPort())

    mapper_head = vtk.vtkPolyDataMapper()
    mapper_head.ScalarVisibilityOff()
    mapper_head.SetInputConnection(contour_head.GetOutputPort())

    actor = vtk.vtkActor()
    actor.SetMapper(mapper)

    actor2 = vtk.vtkActor()
    actor2.SetMapper(mapper2)
    actor2.GetProperty().SetOpacity(0.5)
    actor2.GetProperty().SetColor(1.0, 0.0, 0.0)

    actor_head = vtk.vtkActor()
    actor_head.SetMapper(mapper_head)
    actor_head.GetProperty().SetOpacity(0.2)
    actor_head.GetProperty().SetColor(0.5, 0.0, 0.5)


    renderer.AddActor(actor)
    renderer.AddActor(actor2)
    renderer.AddActor(actor_head)

    renderer.ResetCamera()
    renderer.ResetCameraClippingRange()

    renderer.SetBackground(0.1, 0.1, 0.1)

    renderWindow.Render()

    renderWindowInteractor.SetDesiredUpdateRate(5.0)

    renderWindowInteractor.Start()


def main(filepath1=None, filepath2=None, seed=None):
    path = os.getcwd()
    if filepath1 is None:
        filepath1 = path + '/Data/case6_gre1.nrrd'
    if filepath2 is None:
        filepath2 = path + '/Data/case6_gre2.nrrd'
    if seed is None:
        print("No seed given, using default seed")
        seed = (90, 60, 75)

    image1, image2 = load_image(filepath1, filepath2)
    print("Image read")
    # recalage
    image2_recale = recalage(image1, image2)
    print("Recalage done")
    # # recasting image12_recale
    # CastFilterType = itk.CastImageFilter[itk.Image[itk.US,3], itk.Image[itk.F,3]]

    # castFilter1 = CastFilterType.New()
    # castFilter1.SetInput(image2_recale)
    # castFilter1.Update()
    # image2_recale = castFilter1.GetOutput()
    # print("Recasting done")
    # segmentation
    threshold_tumor = (15, 75)
    connected_threshold_1, connected_threshold_head, pxl_connect_1 = segmentation(image1, seed)
    connected_threshold_2, _, pxl_connect_2 = segmentation(image2_recale, seed)
    print("Segmentation done")
    # visualisation
    print("Croissance de la tumeur (en pourcent): ", (pxl_connect_2 * 100.0) / pxl_connect_1 - 100.0)
    print("Visualisation...")
    print("En vert : tumeur initiale, en rouge : tumeur après croissance, en violet : tête"")
    visualize(connected_threshold_1, connected_threshold_head, connected_threshold_2)
    print("Visualisation done")

if __name__ == "__main__":
    main(*sys.argv[1:], *sys.argv[2:], *sys.argv[3:])