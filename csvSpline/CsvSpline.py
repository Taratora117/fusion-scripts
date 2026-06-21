"""
CsvSpline.py

Fusion 360 / Fusion script.
Prompts you to pick a CSV file of points (x,y or x,y,z per row),
creates a new sketch on the XY plane, and fits a spline through
the points in the order they appear in the file.

CSV format expected:
    x,y
    x,y
    ...
or:
    x,y,z
    x,y,z
    ...

- Header rows (non-numeric first row) are automatically skipped.
- Blank lines are ignored.
- Coordinates are read as centimeters (Fusion's internal API unit).
  If your CSV is in mm or inches, set INPUT_UNIT below.

HOW TO RUN:
1. In Fusion, go to UTILITIES tab -> ADD-INS -> Scripts and Add-Ins (or
   the "Scripts and Add-Ins" icon).
2. Under the "Scripts" tab, click the green "+" and select this file
   (or place it in your Fusion API "Scripts" folder first).
3. Select CsvSpline and click "Run".
4. A file dialog will appear -- pick your CSV.
5. The spline will be created in a new sketch called "CSV Spline".
"""

import adsk.core
import adsk.fusion
import traceback
import csv
import os

# ---- Settings ----------------------------------------------------
# Unit of the numbers in your CSV file. Options: 'cm', 'mm', 'in'
INPUT_UNIT = 'mm'

# Set True to also draw a line closing the last point back to the
# first point (useful for closed profiles like airfoils).
CLOSE_LOOP = False
# --------------------------------------------------------------------

_UNIT_TO_CM = {
    'cm': 1.0,
    'mm': 0.1,
    'in': 2.54,
}


def is_number(s):
    try:
        float(s)
        return True
    except ValueError:
        return False


def read_points_from_csv(path, scale):
    points = []
    with open(path, newline='') as f:
        reader = csv.reader(f)
        for row in reader:
            if not row:
                continue
            row = [c.strip() for c in row if c.strip() != '']
            if len(row) < 2:
                continue
            if not is_number(row[0]):
                # header row, skip
                continue
            x = float(row[0]) * scale
            y = float(row[1]) * scale
            z = float(row[2]) * scale if len(row) >= 3 else 0.0
            points.append((x, y, z))
    return points


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = app.activeProduct

        if not design:
            ui.messageBox('No active Fusion design. Open or create a design first.')
            return

        # --- File picker ---
        dlg = ui.createFileDialog()
        dlg.title = 'Select CSV file of points'
        dlg.filter = 'CSV files (*.csv);;All files (*.*)'
        if dlg.showOpen() != adsk.core.DialogResults.DialogOK:
            return
        csv_path = dlg.filename

        if not os.path.isfile(csv_path):
            ui.messageBox('File not found: {}'.format(csv_path))
            return

        scale = _UNIT_TO_CM.get(INPUT_UNIT, 1.0)
        points = read_points_from_csv(csv_path, scale)

        if len(points) < 2:
            ui.messageBox('Need at least 2 valid points in the CSV. Found {}.'.format(len(points)))
            return

        # --- Build sketch ---
        root_comp = design.rootComponent
        sketches = root_comp.sketches
        xy_plane = root_comp.xYConstructionPlane
        sketch = sketches.add(xy_plane)
        sketch.name = 'CSV Spline'

        points_collection = adsk.core.ObjectCollection.create()
        for (x, y, z) in points:
            points_collection.add(adsk.core.Point3D.create(x, y, z))

        sketch.sketchCurves.sketchFittedSplines.add(points_collection)

        if CLOSE_LOOP:
            lines = sketch.sketchCurves.sketchLines
            first = points_collection.item(0)
            last = points_collection.item(points_collection.count - 1)
            lines.addByTwoPoints(last, first)

        ui.messageBox('Spline created from {} points.\nSketch: "{}"'.format(
            len(points), sketch.name))

    except:
        if ui:
            ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))