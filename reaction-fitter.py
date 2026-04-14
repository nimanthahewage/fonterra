%md
# Reaction fitter
%md
**If you are not familiar with the reaction fitting process or are unsure where to get the relevant data, please read the README.md file which is located in the same folder as this notebook.**
%md
Prepare workspace.
%pip install /Workspace/Shared/packages/possibler_cancellation-1.2.256-py3-none-any.whl
%pip install /Workspace/Shared/packages/dtml_frdc_rdp_solver-1.0.0-py3-none-any.whl
%pip install pysr
import pandas as pd

from matplotlib import pyplot as plt
from pathlib import Path
from pysr import PySRRegressor
from requests.auth import HTTPBasicAuth

from dtml.frdc.solver.client import Client

MODELS_PATH = Path("models/")
url = dbutils.secrets.get(scope="fon-frdc-tst-rdp-01-scope", key="solver-url")
username = dbutils.secrets.get(scope="fon-frdc-tst-rdp-01-scope", key="solver-username")
password = dbutils.secrets.get(scope="fon-frdc-tst-rdp-01-scope", key="solver-password")

solver_client = Client(
    url=url,
    auth=HTTPBasicAuth(
        username=username,
        password=password,
    ),
)
%md
Load data from RDP.
%md
**List all the component ingredients and quantities you want to use in the training reaction fitting process and rename them to match the names used in the DMA model. Define the experiments from which you want to use the data.**
%sql
CREATE OR REPLACE TEMPORARY VIEW training_data AS
SELECT
    component_ingredients.`Pure water` AS W0_pc_H2O_a,
    component_ingredients.`2% caseinate solution` AS W0_mix68, 
    component_ingredients.`400mM NaCl` AS W0_mix83,
    component_ingredients.`1M NaOH` AS W0_mix27, 
    component_ingredients.`1M HCl` AS W0_mix13,
    pH AS pa_Hplus_a,
    Temperature AS T
FROM 
    frdc_tst_std_internal.std_internal_reaction_fitting.datapoints_named_ingredients
WHERE 
    experiment_id IN ('e83bf653-09ae-479b-9672-7db5bec57cf3');
training_data_df = spark.table('training_data').toPandas()
training_data_df = training_data_df.astype(float)
display(training_data_df)
%md
**List all the component ingredients and quantities you want to use in the validation reaction fitting process and rename them to match the names used in the DMA model. Define the experiments from which you want to use the data.**
%sql
CREATE OR REPLACE TEMPORARY VIEW validation_data AS
SELECT
    component_ingredients.`Pure water` AS W0_pc_H2O_a,
    component_ingredients.`Sodium chloride` AS W0_pc_NaCl_a, 
    component_ingredients.`Sodium caseinate` AS W0_pc_Na15H17Cas_p79_a,
    component_ingredients.`0.1M NaOH` AS W0_mix10, 
    component_ingredients.`0.1M HCl` AS W0_mix12,
    pH AS pa_Hplus_a
FROM 
    frdc_tst_std_internal.std_internal_reaction_fitting.datapoints_named_ingredients
WHERE 
    experiment_id IN ('fdc55827-069c-4d80-9438-6759fd9d369e');
validation_data_df = spark.table('validation_data').toPandas()
validation_data_df = validation_data_df.astype(float)
display(validation_data_df)
from IPython.display import HTML
def display_model(title, model):
    return display(HTML(f"<details><summary>{title}</summary><pre>{model}</pre></details>"))
%md
**Change the training model name to a model that corresponds to the component ingredients in the training dataset.**
training_model = open(MODELS_PATH/"equilibrium constants for caseinate training model.txt", "r").read()
display_model("Training model", training_model)
%md
**Change the validation model name to a model that corresponds to the component ingredients in the validation dataset.**
validation_model = open(MODELS_PATH/"equilibrium constants for caseinate validation model.txt", "r").read()
display_model("Validation model", validation_model)
%md
Change the DMA model such that equilibrium constant for H+ partitioning (pK_H+) becomes variable and pH becomes a constant (later bound to the values in the data).
%md
**Remove the current version of the equation you want to improve by the reaction fitting process and transform the measured variable into a constant.**
changed = []
for line in training_model.splitlines():
    # Find where the current version of the equation is by matching its beginning. Then remove the equation from the model.
    if line.startswith("pK83  =  (pa_Hplus_a*pK83_3"):
        continue
    # Change the variable pa_Hplus_a to a constant.
    elif line.startswith("Var pa_Hplus_a ="):
        changed.append("Const pa_Hplus_a = 7")
    else:
        changed.append(line)

training_model_changed = "\n".join(changed)
display_model("Training model (pH const, pK_H variable)", training_model_changed)
%md
Using the FI Solver, calculate the value of pK_H+ and ionic strength for all rows in the training dataset, binding the pH and amounts of ingredients to the values in each row.
training_changed_results = solver_client.run(
    model=training_model_changed,
    fitting_data=training_data_df.to_csv(),
)
training_job_results = training_changed_results.job.results
%md
Extract pH and the calculated value of pK_H+ and ionic strength from the solver results.
%md
**Define the features and the dependent variable you want to use in a symbolic regression.**
features = pd.DataFrame({
    "pa_Hplus_a": pd.Series([result.constants["pa_Hplus_a"] for result in training_job_results]),
    "I2": pd.Series([result.variables["I"] for result in training_job_results]),
    # ^ With I model.fit() returns ValueError: Variable name I is already a function name. We get this error because I denotes the imaginary unit in sympy.
})
dependent_variable = pd.Series([result.variables["pK83"] for result in training_job_results], name="pK83")
%md
Find an expression for pK_H+ where the fitting criterion is having the expression output as close as possible to the calculated value of pK_H+ from above and the inputs are pH and ionic strength from the training dataset.
%md
**Define what functions the new equation should consist of and how long the fitting process should take.**
model = PySRRegressor(
    niterations=20,  # Number of iterations of the algorithm to run.
    unary_operators=[  # Define what functions to use in the new equation.
        "exp",
        "inv(x) = 1/x",
    ],
    extra_sympy_mappings={"inv": lambda x: 1 / x},
)
model.fit(X=features, y=dependent_variable)
expression = str(model.sympy()).replace("I2", "I")
expression
original_data = dependent_variable
predicted_data = model.predict(features)
data_min = min(original_data.min(), predicted_data.min())
data_max = max(original_data.max(), predicted_data.max())

plt.plot([data_min, data_max], [data_min, data_max], color="red")
plt.scatter(original_data, predicted_data)
plt.xlabel('Truth')
plt.ylabel('Prediction')
plt.show()
%md
Insert the found expression to the original DMA model.
%md
**Change the equation to the new version and remove all constants from the old version of the equation.**
changed = []
for line in validation_model.splitlines():
    # Find where the current version of the equation is by matching its beginning. Then change the equation to the new version.
    if line.startswith("pK83  =  (pa_Hplus_a*pK83_3"):
        changed.append(f"pK83  =  {expression}")
    # Remove all constants from the old version of the equation.
    elif line.startswith("Const pK83_"):
        continue
    else:
        changed.append(line)

validation_model_changed = "\n".join(changed)
display_model("Validation model with found expression", validation_model_changed)
%md
Using the FI Solver, calculate the pH for all rows in the validation dataset, binding the amounts of mixtures to the values in each row.
%md
**We want to validate that the new expression generalizes to a different situation. In the validation dataset, there is a measured variable (in this case pH). Drop the measured variable from the validation dataset and use the solver to calculate new values for the originally measured variable (in this case pH) using the model with the new expression. We will compare measured and calculated values of the variable in the next steps.**
validation_changed_results = solver_client.run(
    model=validation_model_changed,
    fitting_data=validation_data_df.drop(columns=["pa_Hplus_a"]).to_csv(),
)
validation_job_results = validation_changed_results.job.results
%md
Add calculated pH values to the validation data.
%md
**From the solver output, extract all constants and variables that are listed in the validation data. Do not forget to add their list to the "on" parameter.**
validation_data_from_solver_df = pd.DataFrame({
    "calculated_pa_Hplus_a": [result.variables["pa_Hplus_a"] for result in validation_job_results],
    "W0_pc_H2O_a": [result.constants["W0_pc_H2O_a"] for result in validation_job_results],
    "W0_pc_NaCl_a": [result.constants["W0_pc_NaCl_a"] for result in validation_job_results],
    "W0_pc_Na15H17Cas_p79_a": [result.constants["W0_pc_Na15H17Cas_p79_a"] for result in validation_job_results],
    "W0_mix10": [result.constants["W0_mix10"] for result in validation_job_results],
    "W0_mix12": [result.constants["W0_mix12"] for result in validation_job_results],
})
combined_validation_data_df = pd.merge(validation_data_df, validation_data_from_solver_df, how="left", on=["W0_pc_H2O_a", "W0_pc_NaCl_a", "W0_pc_Na15H17Cas_p79_a", "W0_mix10", "W0_mix12"])
%md
Compare the calculated value of pH with the measured value of pH from the validation dataset.
df = pd.DataFrame({"0.1M NaOH [ml]": combined_validation_data_df["W0_mix10"], "pH real": combined_validation_data_df["pa_Hplus_a"], "pH calc": combined_validation_data_df["calculated_pa_Hplus_a"]})
display(df)