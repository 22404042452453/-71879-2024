import json
import os

def save_parameters(inputs, filename, default_filename="default_params.json"):
    """
    Saves the parameters from input widgets to a JSON file.

    Args:
        inputs (dict): Dictionary of input widgets (key: widget_name, value: QLineEdit or QComboBox)
        filename (str): Path to the JSON file. If None, uses default_filename.
        default_filename (str): Default filename if filename is None.
    """
    if not filename:
        filename = default_filename

    data = {}
    for key, widget in inputs.items():
        if hasattr(widget, 'text'):  # QLineEdit
            data[key] = widget.text()
        elif hasattr(widget, 'currentText'):  # QComboBox
            data[key] = widget.currentText()
        else:
            # For other widget types, try to get text
            data[key] = getattr(widget, 'toPlainText', lambda: '')()

    os.makedirs(os.path.dirname(filename) if os.path.dirname(filename) else '.', exist_ok=True)
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def load_parameters(inputs, filename, default_filename="default_params.json"):
    """
    Loads parameters from a JSON file into input widgets.

    Args:
        inputs (dict): Dictionary of input widgets (key: widget_name, value: QLineEdit or QComboBox)
        filename (str): Path to the JSON file. If None, uses default_filename.
        default_filename (str): Default filename if filename is None.
    """
    if not filename:
        filename = default_filename

    if not os.path.exists(filename):
        print(f"File {filename} does not exist. Using default values.")
        return

    try:
        with open(filename, 'r', encoding='utf-8') as f:
            data = json.load(f)

        for key, value in data.items():
            if key in inputs:
                widget = inputs[key]
                if hasattr(widget, 'setText'):  # QLineEdit, QTextEdit
                    widget.setText(str(value))
                elif hasattr(widget, 'setCurrentText'):  # QComboBox
                    index = widget.findText(str(value))
                    if index >= 0:
                        widget.setCurrentIndex(index)
    except Exception as e:
        print(f"Error loading parameters from {filename}: {e}")

def get_default_parameters_path():
    """
    Returns the default path for saving parameters.
    Can be customized to use user-specific directories.
    """
    return "default_params.json"
