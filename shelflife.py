%md
# Shelf life prediction
%md

#In the following [document](https://fonterra.sharepoint.com/:b:/r/sites/RDDataAnalytics-DatamoleEngagement/Shared%20Documents/DMP%20-%20Dairy%20Modelling%20Platform/Shelf%20life%20Prediction/MVP_model/Shelf%20life%20prediction%20-%20instructions.pdf?csf=1&web=1&e=OfgC1l), you will find the full motivation, model overview, input variable details, and usage instructions to help you understand and apply the predictive model.

---

### Using the Databricks notebook 

###To make a prediction for your sample, please follow these steps:
###1. Click the **"Run all"** button in the upper-right corner to initialize the notebook.
###2. Enter the input variables using the displayed widget fields.
###3. Click the **"Submit & Predict"** button to generate the prediction.

###Please note that development of this model is currently on hold due to budget constraints. This early version has been shared to provide users with a basic solution in the interim. As a result, it is not fully optimized and may occasionally produce inaccurate predictions. Your feedback will help guide future improvements if the project resumes; with additional time and resources, we anticipate enhancing its performance and reliability.

%pip install -r requirements.txt
# Restart kernel
dbutils.library.restartPython()
# Import libraries
import joblib
import ipywidgets as widgets
from IPython.display import display, Markdown, HTML
import numpy as np
import pandas as pd

# Load joblib file from the current working directory, extract model and threshold
loaded_model = joblib.load("model.joblib")
model_pipe = loaded_model["model"]
threshold = loaded_model["threshold"] # 0.925

# Define lower threshold
lower_threshold = 0.9

# Input widgets with wider layout
style = {'description_width': '180px'}
layout = widgets.Layout(width='320px')

# Define input widgets (allow only >= 0 values)
water_ro_widget = widgets.BoundedFloatText(description="Water RO (%)", style=style, layout=layout, min=0, max=100)
canola_oil_widget = widgets.BoundedFloatText(description="Canola oil (%)", style=style, layout=layout, min=0, max=100)
protein_g_widget = widgets.BoundedFloatText(description="Protein (g/100ml)", style=style, layout=layout, min=0)
monovalent_widget = widgets.BoundedFloatText(description="Monovalents (mMol)", style=style, layout=layout, min=0)

# Individual protein ingredients
protein_ingredients = [
    "Microparticulated whey (%)",
    "Native whey (%)",
    "MPC 4861 (%)", # MPC 1
    "MPC 4862 (%)", # MPC 2
    "MPC 4881 (%)", # MPC 3
    "MPC 4882 (%)", # MPC 4
    "MPC 4887 (%)", # MPC 5
    "MPC 4850 (%)", # MPC 6
    "MPC 4851 (%)", # MPC 7
    "MPI (%)",
    "Ca caseinate (%)",
    "Skim milk powder (%)",
]

protein_widgets = [
    widgets.BoundedFloatText(description=ing, style=style, layout=layout, min=0, max=100)
    for ing in protein_ingredients
]

submit_button = widgets.Button(description="Submit & Predict", button_style='primary')
button_box = widgets.HBox(
    [submit_button],
    layout=widgets.Layout(margin='0px 0px 0px 140px')  # top, right, bottom, left
)
output = widgets.Output()

# Display widgets
input_widgets = widgets.VBox(
    [water_ro_widget, canola_oil_widget, protein_g_widget, monovalent_widget]
    + protein_widgets
    + [widgets.HTML("<br>"), button_box, output]
)
display(input_widgets)

def on_submit(b):
    with output:
        output.clear_output()  # clear previous output

        # Collect inputs safely (default to 0 if None)
        def val(w):
            return 0.0 if w.value is None else w.value

        water_ro = val(water_ro_widget)
        canola_oil = val(canola_oil_widget)
        protein_g = val(protein_g_widget)
        monovalents = val(monovalent_widget)

        # Sum of all listed protein ingredients
        total_proteins_pct = sum(val(w) for w in protein_widgets)

        # Check against division by zero
        if water_ro == 0:
            display(HTML("<span style='color: red;'>⚠️ Error: Water RO (%) cannot be zero for ratio computations.</span>"))
            return
        
        # Guard: percentage-like inputs; their sum must not exceed 100 (i.e., 100%).
        if water_ro + canola_oil + sum(val(w) for w in protein_widgets) > 100 + 1e-6:
            display(HTML("<span style='color: red;'>⚠️ Error: Sum of percentage inputs exceeds 100%.</span>"))
            return

        # Compute features (names kept as expected by the trained model)
        try:
            input_features = {
                'Computed: proteins vs. water ratio': total_proteins_pct / water_ro,
                'Computed: fats vs. water ratio': canola_oil / water_ro,  # fat proxy = Canola oil
                'Computed: monovalents ^ 2': monovalents ** 2,
                'Computed: Protein ^ 2': protein_g ** 2,
            }

            input_df = pd.DataFrame([input_features])
            output_prediction = model_pipe.predict_proba(input_df)[:, 1][0]

            # Single probability → two interpretations via two thresholds
            label_low  = "FAIL" if output_prediction >= lower_threshold else "PASS"  # 0.90 (more aggressive catching FAILs)
            label_high = "FAIL" if output_prediction >= threshold else "PASS"  # 0.925 (more cautious, preserves PASSes)

            display(Markdown("<br><br>"))

            if label_low == label_high:
                # Same decision → keep single-threshold style output
                display(Markdown(
                    f"## <span style='font-size:25px'>Model predicted that the sample is likely to: **{label_high}**</span>"
                ))
            else:
                # Disagreement → show INCONCLUSIVE
                display(Markdown(
                    "## <span style='font-size:25px'>The model prediction is <strong>INCONCLUSIVE</strong> for this sample.</span>"
                ))

        except Exception as e:
            display(HTML(f"<span style='color: red;'>⚠️ Error: {e}</span>"))

# Connect the callback
submit_button.on_click(on_submit)
