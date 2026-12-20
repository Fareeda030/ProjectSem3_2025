"""Build the Experiment Report (English, .docx) from the analysis outputs."""
import json
from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
AN = ROOT / "analysis"
FIG = ROOT / "figures"

res = json.loads((AN / "results.json").read_text(encoding="utf-8"))
lr = res["linear_regression"]
ls = res["lstm"]
st = res["stats"]

doc = Document()

# ---- page and base style --------------------------------------------------
for section in doc.sections:
    section.top_margin = Inches(0.9)
    section.bottom_margin = Inches(0.9)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)

normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(11)


def para(text, style=None, bold=False, italic=False, size=None):
    p = doc.add_paragraph(style=style)
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    if size:
        run.font.size = Pt(size)
    return p


def figure(path, caption):
    doc.add_picture(str(path), width=Inches(6.2))
    doc.paragraphs[-1].alignment = 1
    p = doc.add_paragraph()
    p.alignment = 1
    run = p.add_run(caption)
    run.italic = True
    run.font.size = Pt(9)


def table(headers, rows):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Light Grid Accent 1"
    for i, h in enumerate(headers):
        t.rows[0].cells[i].text = h
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = str(v)
    return t


# ---- title ----------------------------------------------------------------
title = doc.add_heading("Experiment Report: Soil Moisture Trend Modelling and Prediction", level=0)
para("Project Semester 3 — public dataset experiment", italic=True)
para("Report date: 14 December 2026", size=10)
para("")

# ---- 1 objective ----------------------------------------------------------
doc.add_heading("1  Objective", level=1)
para("This experiment develops and compares two predictors of soil moisture 12 hours ahead: "
     "a simple linear regression baseline and a lightweight LSTM network. It validates the whole "
     "preprocessing → analysis → modelling → evaluation pipeline on a public dataset while the "
     "Raspberry Pi soil-moisture logger is being completed. The same pipeline will later be "
     "re-run on the 12-hour field test recorded by the device.")

# ---- 2 data ---------------------------------------------------------------
doc.add_heading("2  Data", level=1)

doc.add_heading("2.1  Source", level=2)
para("The series was obtained from the Open-Meteo public API ("
     "https://api.open-meteo.com), which serves the ERA5-Land reanalysis for soil variables. "
     "Coordinates: 32.20° N, 118.72° E (NUIST campus, Nanjing, China). "
     "No API key is required and the data are freely available, so the experiment is reproducible.")

doc.add_heading("2.2  Variables and sampling", level=2)
para("The hourly series covers 1 November – 14 December 2026 (1056 hourly records). Four "
     "variables were downloaded: soil moisture at 0–7 cm (m³/m³), soil temperature at 0–7 cm "
     "(°C), air temperature at 2 m (°C) and relative humidity at 2 m (%). Because the assignment "
     "specifies a 30-minute sampling interval, the hourly series was linearly interpolated onto "
     "a 30-minute grid, giving 2111 samples. Two rain-free windows were extracted for the "
     "figures: a 48-hour window (8 November 20:00 – 10 November 19:30), in which the soil "
     "moisture falls from 0.420 to 0.378 m³/m³, and a 13-day dry-down period used for model "
     "training (18 November 12:00 – 2 December 16:00).")

doc.add_heading("2.3  Descriptive statistics", level=2)
para("Table 1 summarises the four variables over the complete series. Soil moisture varies "
     "between 0.260 and 0.446 m³/m³ (mean 0.364), while soil temperature ranges from 3.4 to "
     "22.8 °C, which is typical for late autumn in Nanjing.")
para("Table 1. Descriptive statistics of the 2111-sample series.", italic=True, size=9)
table(["Variable", "Mean", "Std", "Min", "Max"],
      [["Soil moisture (m³/m³)", f"{st['soil_moisture_mean']:.3f}",
        f"{st['soil_moisture_std']:.3f}", f"{st['soil_moisture_min']:.3f}",
        f"{st['soil_moisture_max']:.3f}"],
       ["Soil temperature (°C)", f"{st['soil_temp_mean']:.2f}",
        f"{st['soil_temp_std']:.2f}", f"{st['soil_temp_min']:.2f}",
        f"{st['soil_temp_max']:.2f}"],
       ["Air temperature (°C)", f"{st['air_temp_mean']:.2f}",
        f"{st['air_temp_std']:.2f}", f"{st['air_temp_min']:.2f}",
        f"{st['air_temp_max']:.2f}"],
       ["Relative humidity (%)", f"{st['rh_mean']:.2f}",
        f"{st['rh_std']:.2f}", f"{st['rh_min']:.0f}", f"{st['rh_max']:.0f}"]])
para("")
figure(FIG / "fig1_series_48h.png",
       "Figure 1. 48-hour rain-free window: (top) soil moisture, (bottom) soil and air temperature.")

# ---- 3 preprocessing ------------------------------------------------------
doc.add_heading("3  Preprocessing", level=1)

doc.add_heading("3.1  Denoising", level=2)
para("A 3-point centred moving average was applied to both soil moisture and soil temperature. "
     "At a 30-minute sampling interval this smoothing covers 1.5 hours and removes the "
     "sample-to-sample fluctuations produced by interpolation and by the analysis increments of "
     "the reanalysis product, without flattening the drying trend. The effect is shown in "
     "Figure 2.")
figure(FIG / "fig2_denoise.png",
       "Figure 2. Raw soil moisture (light) and the 3-point moving average (dark).")

doc.add_heading("3.2  Normalisation", level=2)
para("Each variable was min–max scaled to [0, 1]: x′ = (x − min) / (max − min), with the "
     "minimum and maximum taken from the training part of the series. Predictions are "
     "denormalised before the error metrics are computed so that RMSE and MAE are reported in "
     "the original unit (m³/m³).")

doc.add_heading("3.3  Sliding windows and data split", level=2)
para("Each model input is the preceding 6 hours of data (12 samples) of soil moisture and soil "
     "temperature; the target is the soil moisture 12 hours (24 samples) after the last input "
     "sample. This yields n = 2076 window/target pairs. The split is chronological, not random: "
     "the first 70 % (1453 pairs) train the models and the last 30 % (623 pairs) are used for "
     "testing. Shuffling would leak future information into the training set.")

# ---- 4 models -------------------------------------------------------------
doc.add_heading("4  Models", level=1)

doc.add_heading("4.1  Linear regression", level=2)
para("A simple linear regression was fitted by ordinary least squares (numpy.linalg.lstsq). "
     "Three predictors are used: the last soil moisture, the last soil temperature, and the "
     "change in soil moisture across the 6-hour window. In normalised units the fitted equation is")
para("ŷ = 0.8963 · sm_last + 0.2151 · st_last + 0.0336 · Δsm − 0.0503", italic=True)
para("The positive coefficient on Δsm is worth noting: the model links a recent decline with a "
     "further decline 12 hours later, i.e. it captures persistence of the drying process. The "
     "model has four parameters, so it is a transparent baseline.")

doc.add_heading("4.2  LSTM", level=2)
para("A single-layer LSTM with 8 hidden units followed by a linear output unit was implemented "
     "in NumPy (forward pass, back-propagation through time and Adam optimiser), trained for 500 "
     "epochs with a learning rate of 0.02 on the full batch, minimising mean squared error. The "
     "small size was chosen deliberately: with about 1,450 training windows, a larger network "
     "overfits, and the assignment asks for a lightweight LSTM. Training loss is shown in "
     "Figure 4.")

# ---- 5 results ------------------------------------------------------------
doc.add_heading("5  Results", level=1)
para("Table 2 reports the test-set errors. The two models perform almost identically: the LSTM "
     "reduces MAE by about 3 % and RMSE by 0.3 % relative to linear regression, and its R² is "
     "marginally higher.")
para("Table 2. Test-set performance (623 samples).", italic=True, size=9)
table(["Model", "RMSE (m³/m³)", "MAE (m³/m³)", "R²"],
      [["Linear regression", f"{lr['test']['rmse']:.4f}", f"{lr['test']['mae']:.4f}",
        f"{lr['test']['r2']:.3f}"],
       ["LSTM", f"{ls['test']['rmse']:.4f}", f"{ls['test']['mae']:.4f}",
        f"{ls['test']['r2']:.3f}"]])
para("")
para("Table 3. Training-set performance.", italic=True, size=9)
table(["Model", "RMSE (m³/m³)", "MAE (m³/m³)", "R²"],
      [["Linear regression", f"{lr['train']['rmse']:.4f}", f"{lr['train']['mae']:.4f}",
        f"{lr['train']['r2']:.3f}"],
       ["LSTM", f"{ls['train']['rmse']:.4f}", f"{ls['train']['mae']:.4f}",
        f"{ls['train']['r2']:.3f}"]])
para("")
figure(FIG / "fig3_prediction.png",
       "Figure 3. Measured soil moisture and the 12-hour-ahead forecasts of both models on the "
       "test set.")
figure(FIG / "fig4_loss.png", "Figure 4. LSTM training loss (log scale).")

# ---- 6 discussion ---------------------------------------------------------
doc.add_heading("6  Discussion", level=1)
para("Both models explain about 68 % of the variance of the 12-hour-ahead soil moisture. The "
     "main errors occur around sudden changes caused by rain or snow: a forecast based on the "
     "previous 6 hours cannot anticipate an event that has not yet appeared in the input. "
     "Outside these events both models track the drying curve closely.")
para("The LSTM's advantage is modest because the target is a slowly varying, strongly "
     "autocorrelated signal. With only two input variables and a 6-hour window, a three-feature "
     "linear model is already a good approximation, and the extra capacity of the network adds "
     "little. This is a useful result for the report: it shows that the choice of model should "
     "be justified by the data, not by model popularity.")
para("The experiment also reveals a property of the data source. ERA5-Land soil moisture is a "
     "reanalysis product: its increments (e.g. a sudden 0.01 m³/m³ jump in Figure 1) are "
     "assimilation artefacts, not physical drying or wetting. This is why a moving-average filter "
     "is necessary, and it should be mentioned as a limitation of using public data instead of "
     "in-situ measurements.")

# ---- 7 future -------------------------------------------------------------
doc.add_heading("7  Next Step: Field Test with the Device", level=1)
para("The Raspberry Pi 5 + ADS1115 + FC-28 probe logger will record a 12-hour field test with a "
     "30-minute interval (24 samples) to demonstrate the working system in the video. "
     "Temperature during the test is taken from the same Open-Meteo service. The stored CSV "
     "will be merged with the weather series on the timestamp column and the pipeline above "
     "will be re-run on that data. The public-dataset results in this report should be "
     "regarded as development/validation results and will be reported as such.")

doc.save(AN / "Experiment_Report.docx")
print("saved", AN / "Experiment_Report.docx")
