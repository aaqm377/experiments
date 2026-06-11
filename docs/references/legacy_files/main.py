#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 15:20:04 2025

@author: andres

Main script for data import and plotting.
"""

# ====================================================================================================

## Loading an experimental folder
import importlib
import yaml
import os
import sys
import tkinter as tk
from tkinter import filedialog





# Add the base directory (where 'main.py' is) to Python's module path
script_dir = os.path.dirname(os.path.abspath(__file__))                  # → /.../Experiments
os.chdir(script_dir)

if script_dir not in sys.path:
    sys.path.insert(0, script_dir)





# Import configuration parameters from .yaml file
def load_config(experiment_path):
    config_file = os.path.join(experiment_path, "config.yaml")
    with open(config_file, "r") as f:
        return yaml.safe_load(f)





# Import desired function from module according to config.yaml
def dynamic_import(module_path, function_name):
    
    # For module: script name should follow {import_type} or {plot_type}
    try:
        module = importlib.import_module(module_path)
    except ModuleNotFoundError as e:
        print("\n❌ ModuleNotFoundError:")
        print(f"  → Tried to import module: '{module_path}'")
        print(f"  → Error message: {e}")
        raise



    # For function: function name IN module should follow "extract_{import_type}_data" or "plot_{plot_type}
    try:
        func = getattr(module, function_name)
    except AttributeError as e:
        print("\n❌ AttributeError:")
        print(f"  → Module '{module_path}' found, but function '{function_name}' does not exist.")
        print(f"  → Error message: {e}")
        raise
                                                                                                                                                                         
    return func






# Select main experimental folder that contains raw_data folder with raw_data.xlsx, template.xlsx, and plate_setup.xlsx
def select_experiment_folder():
    root = tk.Tk()
    root.withdraw()  # Hide the root window
    
    initial_dir = os.path.dirname(os.path.abspath(__file__))
    folder = filedialog.askdirectory(title="Select Experiment Folder", initialdir=f'{initial_dir}/Experiments/experiment_data')
    return folder






# Run extraction and plotting
def main():
    experiment_path = select_experiment_folder()
    if not experiment_path:
        print("No folder selected. Exiting.")
        return

    # Export configuration parameters from config.yaml
    config = load_config(experiment_path)
    import_type = f"{config['readout_type']}_{config['readout']}"
    module_type = f"{config['wavelength_num']}_wavelengths_{config['readout']}"
    data_file = os.path.abspath(os.path.join(experiment_path, 'raw_data', config["data_file"]))


    # Create a results folder
    results_folder = os.path.join(experiment_path, 'results')
    os.makedirs(results_folder, exist_ok=True)


    # Import data and create dataframe
    import_func = dynamic_import(
        f"functions.data_import.{import_type}",       # Which .py file
        f"extract_{module_type}_data"                 # Which function
        )
    df, wavelength_list = import_func(data_file, config)

    
    # Transform dataframe for analysis and plotting
    transform_func = dynamic_import(
        "functions.df_transform.data_transform",      # Which .py file
        "df_transform_data"                           # Which function
        )
    grouped, df, norm_string = transform_func(results_folder, df, wavelength_list, config)



    # # Plot dataframe (per type of graph)
    # plot_func = dynamic_import(
    #     f"functions.plotting.{plot_type}",            # Which .py file
    #     f"plot_{plot_type}")                          # Which function
    # plot_func(grouped, df, experiment_path, wavelength_list, norm_string, config)
    
    if config['bar_graph']:
        plot_func = dynamic_import(
            "functions.plotting.bar_graph",            # Which .py file
            "plot_bar_graph")                          # Which function
        plot_func(grouped, df, experiment_path, wavelength_list, norm_string, config)

    if config['line_graph']:
        plot_func = dynamic_import(
            "functions.plotting.line_graph",            # Which .py file
            "plot_line_graph")                          # Which function
        plot_func(grouped, df, experiment_path, wavelength_list, norm_string, config)
        
    if config['MIC_graph']:
        plot_func = dynamic_import(
            "functions.plotting.MIC_graph",            # Which .py file
            "plot_MIC_graph")                          # Which function
        plot_func(grouped, df, experiment_path, wavelength_list, norm_string, config)






# Run as main program, not function
if __name__ == "__main__":
    main()
