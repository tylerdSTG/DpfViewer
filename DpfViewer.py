import ansys.dpf.core as dpf
import numpy as np
import os 
from pathlib import Path
# --- Import widgets and display utilities ---
import ipywidgets as widgets
from IPython.display import display, clear_output
import warnings
warnings.filterwarnings('ignore')
warnings.simplefilter('ignore')



class DpfViewer():

    def __init__(self, result_dir:Path):
        self.result_dir:Path = result_dir
        self.result_files:list[Path] = self.get_mech_results_files(self.result_dir)
        self.model:dpf.Model = self.load_model()
        
        # 1) Result_type Dropdown
        self.result_type_dropdown:widgets.Dropdown = widgets.Dropdown(
            options=['Deformation', 'Stress', 'Elastic Strain', "Plastic Strain","Structural Temperature"],
            value='Deformation',             # default selected value
            description='Result Type:',
            disabled=False,
        )

        # 2) Time step Dropdown menu most recent first
        self.result_set_dropdown:widgets.Dropdown = widgets.Dropdown(
            options= self.model_times,
            value=self.model_times[0],             # default selected value
            description='Analysis Time:',
            disabled=False,
        )

        # 3) Float input box
        self.scale_factor_input:widgets.FloatText = widgets.FloatText(
            value=1.0,
            description='Scale Factor:',
            disabled=False
        )

        # 4) Button to submit
        self.submit_button:widgets.Button = widgets.Button(
            description='Submit',
            button_style='primary',
            tooltip='Click to submit values'
        )

        # --- Event handler for button ---
        self.output_area:widgets.Output = widgets.Output()  # Place results here
        self.submit_button.on_click(self.on_submit_clicked)
        display(
            self.result_type_dropdown, 
            self.result_set_dropdown, 
            self.scale_factor_input, 
            self.submit_button, 
            self.output_area
            )

    @property
    def model_times(self) -> list[float]:
        return [float(i) for i in reversed(self.model.metadata.time_freq_support.time_frequencies.data)]

    @staticmethod
    def get_mech_results_files(directory: str) -> list[Path]:
        result_ext = ["rst","rth","rmg"]
        contents = os.listdir(directory)
        def filter_func(x): 
            return any(x.endswith(ext) for ext in result_ext)
    
        return [Path(os.path.join(directory,f)) for f in contents if filter_func(f)]


    @staticmethod
    def match_result(model, result_type) -> dpf.results.Result:
        match result_type.lower().replace(" ", "_"):
            case "deformation":
                return model.results.displacement
            case "stress":
                return model.results.stress.on_location("Nodal")
            case "elastic_strain":
                return model.results.elastic_strain.on_location("Nodal")
            case "plastic_strain":
                # self.clim = np.linspace(0.000625,0.0042,7)
                return model.results.plastic_strain.on_location("Nodal")
            case "structural_temperature":
                return model.results.structural_temperature.on_location("Nodal")
            case _ :
                raise ValueError("Literal provided for 'result_type' could not be matched against an expected value") 


    def load_model(self) -> dpf.Model:
        data_src = dpf.DataSources()
        for i,rst in enumerate(self.result_files):
            data_src.set_domain_result_file_path(rst, i)

        return dpf.Model(data_src)

    def on_submit_clicked(self,b) -> None:
        times = self.model_times
        with self.output_area:
            clear_output()
            
            print(f"Selected Time Step: {self.result_set_dropdown.value}")
            print(f"Scale Factor: {self.scale_factor_input.value}")

            
            scoping = dpf.Scoping()
            scoping.location = "Time"
            scoping.ids = [len(times) - times.index(self.result_set_dropdown.value)]
            deformation = self.model.results.displacement.on_time_scoping(scoping).eval()
            res = self.match_result(self.model, self.result_type_dropdown.value)
            _ = (
                res
                    .on_time_scoping(scoping)
                    .eval()
                    .plot(show_edges = False, 
                            deform_by = deformation[0], 
                            scale_factor = self.scale_factor_input.value,
                            notebook= True
                        )
            )