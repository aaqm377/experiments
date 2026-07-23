#!/usr/bin/env python3
"""Local Marimo control surface for experiment setup, processing, and browsing."""

import marimo

__generated_with = "0.23.14"
app = marimo.App(width="full")


@app.cell
def _():
    from datetime import datetime
    from pathlib import Path

    import marimo as mo

    from functions.main_hub.config_builder import (
        build_master_config_preview,
        discover_config_modules,
        module_catalog_by_key,
        modules_for_step,
        parse_master_config_draft,
        write_master_config,
    )
    from functions.main_hub.integrated_setup import (
        BLANK_PRESET,
        CONTROL_OPTIONS,
        LAYOUT_FIELDS,
        PLATE_TYPE_OPTIONS,
        REFERENCE_OPTIONS,
        SELECTION_OPTIONS,
        apply_well_values,
        build_plate_setup_preview,
        clear_wells,
        create_setup_draft,
        plate_grid_rows,
        propose_setup,
        save_integrated_setup,
        selected_cells_to_wells,
        set_plate_type,
    )
    from functions.main_hub.controller import (
        build_pipeline_stdin,
        copy_source_files,
        discover_runs,
        launch_template_designer,
        matching_source_files,
        open_local_path,
        regenerate_report,
        run_pipeline,
    )

    return (
        Path,
        BLANK_PRESET,
        CONTROL_OPTIONS,
        LAYOUT_FIELDS,
        PLATE_TYPE_OPTIONS,
        REFERENCE_OPTIONS,
        SELECTION_OPTIONS,
        apply_well_values,
        build_master_config_preview,
        build_plate_setup_preview,
        build_pipeline_stdin,
        clear_wells,
        copy_source_files,
        create_setup_draft,
        datetime,
        discover_config_modules,
        discover_runs,
        launch_template_designer,
        matching_source_files,
        mo,
        module_catalog_by_key,
        modules_for_step,
        open_local_path,
        parse_master_config_draft,
        plate_grid_rows,
        propose_setup,
        regenerate_report,
        run_pipeline,
        save_integrated_setup,
        selected_cells_to_wells,
        set_plate_type,
        write_master_config,
    )


@app.cell
def _(mo):
    workflow_tabs = mo.ui.tabs(
        {
            "1 · Set up a new run": "",
            "2 · Process a run": "",
            "3 · Browse results": "",
        },
        value="1 · Set up a new run",
        lazy=False,
    )
    return (workflow_tabs,)


@app.cell
def _(mo):
    refresh_runs = mo.ui.refresh(
        options=["30s", "1m", "5m"],
        default_interval=None,
        label="Refresh experiment list",
    )
    return (refresh_runs,)


@app.cell
def _(discover_runs, refresh_runs):
    _refresh_tick = refresh_runs.value
    run_records = discover_runs()
    run_rows = [record.table_row() for record in run_records]
    return run_records, run_rows


@app.cell
def _(mo, run_records):
    run_options = {
        f"{record.name} · {record.status}": record.name
        for record in run_records
    }
    default_run_label = next(iter(run_options), None)
    run_selector = mo.ui.dropdown(
        options=run_options,
        value=default_run_label,
        allow_select_none=False,
        searchable=True,
        label="Selected experiment",
        full_width=True,
        disabled=not run_options,
    )
    return (run_selector,)


@app.cell
def _(matching_source_files, run_records, run_selector):
    selected_run = next(
        (record for record in run_records if record.name == run_selector.value),
        None,
    )
    drive_source_files = (
        matching_source_files(selected_run) if selected_run is not None else ()
    )
    return drive_source_files, selected_run


@app.cell
def _(drive_source_files, mo, selected_run):
    source_options = {}
    drive_labels = []
    for source_path in drive_source_files:
        label = f"Drive source · {source_path.name}"
        source_options[label] = str(source_path)
        drive_labels.append(label)
    raw_labels = []
    if selected_run is not None:
        for raw_path in selected_run.raw_files:
            label = f"Existing raw data · {raw_path.name}"
            source_options[label] = str(raw_path)
            raw_labels.append(label)

    if selected_run is not None and selected_run.requires_two_sources:
        default_pair = (
            drive_labels[:2]
            if len(drive_labels) >= 2
            else raw_labels[:2]
        )
    else:
        default_pair = (drive_labels or raw_labels)[:1]
    primary_default = default_pair[0] if default_pair else None
    secondary_default = default_pair[1] if len(default_pair) > 1 else None
    primary_source = mo.ui.dropdown(
        options=source_options,
        value=primary_default,
        allow_select_none=True,
        searchable=True,
        label="Primary source · OD/reference or snapshot",
        full_width=True,
        disabled=not source_options,
    )
    secondary_source = mo.ui.dropdown(
        options=source_options,
        value=secondary_default,
        allow_select_none=True,
        searchable=True,
        label=(
            "Secondary source · wavelength or time series"
            if selected_run is not None and selected_run.requires_two_sources
            else "Secondary source · not required"
        ),
        full_width=True,
        disabled=(
            not source_options
            or selected_run is None
            or not selected_run.requires_two_sources
        ),
    )
    process_confirm = mo.ui.checkbox(
        label=(
            "I reviewed the selected run and source roles. Drive files may "
            "replace same-named files in raw_data."
        )
    )
    process_button = mo.ui.run_button(
        label="Copy selected sources and run pipeline",
        kind="success",
        full_width=True,
        disabled=selected_run is None,
    )
    return (
        primary_source,
        process_button,
        process_confirm,
        secondary_source,
    )


@app.cell
def _(mo):
    setup_name = mo.ui.text(
        placeholder="YYMMDD_experiment_family_r1",
        label="New experiment name",
        full_width=True,
    )
    setup_plate_format = mo.ui.dropdown(
        options=["6", "12", "24", "48", "96"],
        value="96",
        label="Plate format",
        full_width=True,
    )
    setup_button = mo.ui.run_button(
        label="Launch plate-layout designer",
        kind="success",
        full_width=True,
    )
    return setup_button, setup_name, setup_plate_format


@app.cell
def _(mo):
    get_setup_draft, set_setup_draft = mo.state(None)
    get_setup_plate, set_setup_plate = mo.state(1)
    return (
        get_setup_draft,
        get_setup_plate,
        set_setup_draft,
        set_setup_plate,
    )


@app.cell
def _(datetime, mo):
    integrated_setup_mode = mo.ui.radio(
        options={
            "Start a new family": "new",
            "Clone a previous family": "clone",
        },
        value="Start a new family",
        inline=True,
        label="Starting point",
    )
    integrated_setup_date = mo.ui.text(
        value=datetime.now().strftime("%y%m%d"),
        label="Run date · YYMMDD",
        full_width=True,
    )
    return integrated_setup_date, integrated_setup_mode


@app.cell
def _(integrated_setup_mode, mo, run_records):
    _cloneable_runs = [
        record
        for record in run_records
        if (record.path / "gen_template_info.yaml").is_file()
    ]
    integrated_clone_options = {
        record.name: str(record.path)
        for record in _cloneable_runs
    }
    _default_clone = next(iter(integrated_clone_options), None)
    integrated_clone_source = mo.ui.dropdown(
        options=integrated_clone_options,
        value=_default_clone,
        allow_select_none=False,
        searchable=True,
        label="Previous run to clone",
        full_width=True,
        disabled=(
            integrated_setup_mode.value != "clone"
            or not integrated_clone_options
        ),
    )
    integrated_setup_family = mo.ui.text(
        placeholder=(
            "Leave blank to keep the source family"
            if integrated_setup_mode.value == "clone"
            else "experiment_family"
        ),
        label="Experiment family",
        full_width=True,
    )
    integrated_plate_format = mo.ui.dropdown(
        options=["6", "12", "24", "48", "96"],
        value="96",
        label="Plate format",
        full_width=True,
        disabled=integrated_setup_mode.value == "clone",
    )
    integrated_plate_count = mo.ui.number(
        start=1,
        stop=8,
        step=1,
        value=1,
        label="Number of plates",
        full_width=True,
        disabled=integrated_setup_mode.value == "clone",
    )
    integrated_default_plate_type = mo.ui.dropdown(
        options=["Exposure", "Readout"],
        value="Exposure",
        label="Default plate type",
        full_width=True,
        disabled=integrated_setup_mode.value == "clone",
    )
    integrated_initialize_button = mo.ui.run_button(
        label="Create editable setup draft",
        kind="success",
        full_width=True,
    )
    return (
        integrated_clone_source,
        integrated_default_plate_type,
        integrated_initialize_button,
        integrated_plate_count,
        integrated_plate_format,
        integrated_setup_family,
    )


@app.cell
def _(
    Path,
    integrated_clone_source,
    integrated_setup_date,
    integrated_setup_family,
    integrated_setup_mode,
    propose_setup,
    run_records,
):
    integrated_setup_proposal = None
    integrated_proposal_error = None
    try:
        _source = (
            Path(integrated_clone_source.value)
            if (
                integrated_setup_mode.value == "clone"
                and integrated_clone_source.value
            )
            else None
        )
        integrated_setup_proposal = propose_setup(
            mode=integrated_setup_mode.value,
            run_date=integrated_setup_date.value,
            family=integrated_setup_family.value,
            existing_runs=run_records,
            source_run=_source,
        )
    except Exception as exc:
        integrated_proposal_error = str(exc)
    return integrated_proposal_error, integrated_setup_proposal


@app.cell
def _(
    create_setup_draft,
    integrated_default_plate_type,
    integrated_initialize_button,
    integrated_plate_count,
    integrated_plate_format,
    integrated_setup_proposal,
    set_setup_draft,
    set_setup_plate,
):
    integrated_initialize_error = None
    integrated_initialize_message = None
    if integrated_initialize_button.value:
        try:
            if integrated_setup_proposal is None:
                raise ValueError("Resolve the setup details before creating a draft.")
            _draft = create_setup_draft(
                integrated_setup_proposal,
                plate_format=int(integrated_plate_format.value),
                num_plates=int(integrated_plate_count.value),
                default_plate_type=integrated_default_plate_type.value,
            )
            set_setup_draft(_draft)
            set_setup_plate(1)
            integrated_initialize_message = (
                f"Loaded editable setup for {_draft.experiment_name}."
            )
        except Exception as exc:
            integrated_initialize_error = str(exc)
    return integrated_initialize_error, integrated_initialize_message


@app.cell
def _(get_setup_draft):
    integrated_setup_draft = get_setup_draft()
    return (integrated_setup_draft,)


@app.cell
def _(
    get_setup_plate,
    integrated_setup_draft,
    mo,
    set_setup_plate,
):
    _plate_options = (
        {
            f"Plate {index} · {plate_type}": index
            for index, plate_type in enumerate(
                integrated_setup_draft.plate_types,
                start=1,
            )
        }
        if integrated_setup_draft is not None
        else {"No draft loaded": 1}
    )
    _requested_plate = get_setup_plate()
    _plate = (
        min(max(int(_requested_plate), 1), integrated_setup_draft.num_plates)
        if integrated_setup_draft is not None
        else 1
    )
    _plate_label = next(
        (
            label
            for label, value in _plate_options.items()
            if value == _plate
        ),
        next(iter(_plate_options)),
    )
    integrated_plate_selector = mo.ui.dropdown(
        options=_plate_options,
        value=_plate_label,
        allow_select_none=False,
        label="Plate to edit",
        on_change=set_setup_plate,
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    return (integrated_plate_selector,)


@app.cell
def _(
    PLATE_TYPE_OPTIONS,
    integrated_plate_selector,
    integrated_setup_draft,
    mo,
    plate_grid_rows,
):
    if integrated_setup_draft is None:
        _grid_rows = [{"Row": "", "Layout": "Create a setup draft to begin."}]
        _current_plate_type = "Exposure"
        _wrapped_columns = ["Layout"]
        _column_widths = {"Row": 60, "Layout": 320}
    else:
        _grid_rows = plate_grid_rows(
            integrated_setup_draft,
            int(integrated_plate_selector.value),
        )
        _current_plate_type = integrated_setup_draft.plate_types[
            int(integrated_plate_selector.value) - 1
        ]
        _wrapped_columns = [
            key for key in _grid_rows[0] if key != "Row"
        ]
        _column_widths = {
            key: (58 if key == "Row" else 150)
            for key in _grid_rows[0]
        }
    integrated_plate_grid = mo.ui.table(
        _grid_rows,
        selection="multi-cell" if integrated_setup_draft is not None else None,
        pagination=False,
        show_column_summaries=False,
        show_data_types=False,
        show_download=False,
        show_search=False,
        freeze_columns_left=["Row"],
        wrapped_columns=_wrapped_columns,
        column_widths=_column_widths,
        max_height=620,
        label="Select one or more wells",
    )
    _plate_type_label = next(
        (
            value
            for value in PLATE_TYPE_OPTIONS
            if value == _current_plate_type
        ),
        "Exposure",
    )
    integrated_plate_type = mo.ui.dropdown(
        options=list(PLATE_TYPE_OPTIONS),
        value=_plate_type_label,
        label="Selected plate type",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    integrated_plate_type_button = mo.ui.run_button(
        label="Update plate type",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    return (
        integrated_plate_grid,
        integrated_plate_type,
        integrated_plate_type_button,
    )


@app.cell
def _(
    CONTROL_OPTIONS,
    LAYOUT_FIELDS,
    REFERENCE_OPTIONS,
    SELECTION_OPTIONS,
    integrated_setup_draft,
    mo,
):
    _field_labels = {
        field.replace("_", " ").title(): field
        for field in LAYOUT_FIELDS
    }
    integrated_apply_fields = mo.ui.multiselect(
        options=_field_labels,
        value=[],
        label="Fields to apply to selected wells",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    integrated_well_preset = mo.ui.radio(
        options={"Custom values": "custom", "Blank preset": "blank"},
        value="Custom values",
        inline=True,
        label="Well preset",
        disabled=integrated_setup_draft is None,
    )
    integrated_condition = mo.ui.text(
        label="Condition",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    integrated_reporter = mo.ui.text(
        label="Reporter",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    integrated_selection = mo.ui.dropdown(
        options=list(SELECTION_OPTIONS),
        value="",
        label="Selection",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    integrated_parameter_1 = mo.ui.text(
        label="Parameter 1",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    integrated_parameter_1_value = mo.ui.text(
        label="Parameter 1 value",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    integrated_parameter_1_units = mo.ui.text(
        label="Parameter 1 units",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    integrated_parameter_2 = mo.ui.text(
        label="Parameter 2",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    integrated_parameter_2_value = mo.ui.text(
        label="Parameter 2 value",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    integrated_parameter_2_units = mo.ui.text(
        label="Parameter 2 units",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    integrated_replicate = mo.ui.number(
        start=1,
        stop=1000,
        step=1,
        value=1,
        label="Replicate",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    integrated_control = mo.ui.dropdown(
        options=list(CONTROL_OPTIONS),
        value="",
        label="Control",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    integrated_reference = mo.ui.dropdown(
        options=list(REFERENCE_OPTIONS),
        value="",
        label="Reference",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    integrated_apply_button = mo.ui.run_button(
        label="Apply to selected wells",
        kind="success",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    integrated_clear_button = mo.ui.run_button(
        label="Clear selected wells",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    return (
        integrated_apply_button,
        integrated_apply_fields,
        integrated_clear_button,
        integrated_condition,
        integrated_control,
        integrated_parameter_1,
        integrated_parameter_1_units,
        integrated_parameter_1_value,
        integrated_parameter_2,
        integrated_parameter_2_units,
        integrated_parameter_2_value,
        integrated_reference,
        integrated_replicate,
        integrated_reporter,
        integrated_selection,
        integrated_well_preset,
    )


@app.cell
def _(
    BLANK_PRESET,
    apply_well_values,
    clear_wells,
    integrated_apply_button,
    integrated_apply_fields,
    integrated_clear_button,
    integrated_condition,
    integrated_control,
    integrated_parameter_1,
    integrated_parameter_1_units,
    integrated_parameter_1_value,
    integrated_parameter_2,
    integrated_parameter_2_units,
    integrated_parameter_2_value,
    integrated_plate_grid,
    integrated_plate_selector,
    integrated_plate_type,
    integrated_plate_type_button,
    integrated_reference,
    integrated_replicate,
    integrated_reporter,
    integrated_selection,
    integrated_setup_draft,
    integrated_well_preset,
    selected_cells_to_wells,
    set_plate_type,
    set_setup_draft,
):
    integrated_layout_error = None
    integrated_layout_message = None
    if integrated_plate_type_button.value:
        try:
            if integrated_setup_draft is None:
                raise ValueError("Create a setup draft first.")
            _plate = int(integrated_plate_selector.value)
            set_setup_draft(
                set_plate_type(
                    integrated_setup_draft,
                    _plate,
                    integrated_plate_type.value,
                )
            )
            integrated_layout_message = (
                f"Updated plate {_plate} to {integrated_plate_type.value}."
            )
        except Exception as exc:
            integrated_layout_error = str(exc)
    elif integrated_apply_button.value or integrated_clear_button.value:
        try:
            if integrated_setup_draft is None:
                raise ValueError("Create a setup draft first.")
            _plate = int(integrated_plate_selector.value)
            _wells = selected_cells_to_wells(
                integrated_plate_grid.value,
                plate=_plate,
                plate_format=integrated_setup_draft.plate_format,
            )
            if integrated_clear_button.value:
                _updated = clear_wells(integrated_setup_draft, _wells)
                _verb = "Cleared"
            else:
                if integrated_well_preset.value == "blank":
                    _values = BLANK_PRESET
                else:
                    if not integrated_apply_fields.value:
                        raise ValueError(
                            "Choose at least one field to apply to the selected wells."
                        )
                    _all_values = {
                        "condition": integrated_condition.value,
                        "reporter": integrated_reporter.value,
                        "selection": integrated_selection.value,
                        "parameter_1": integrated_parameter_1.value,
                        "parameter_1_value": integrated_parameter_1_value.value,
                        "parameter_1_units": integrated_parameter_1_units.value,
                        "parameter_2": integrated_parameter_2.value,
                        "parameter_2_value": integrated_parameter_2_value.value,
                        "parameter_2_units": integrated_parameter_2_units.value,
                        "replicate": int(integrated_replicate.value),
                        "control": integrated_control.value,
                        "reference": integrated_reference.value,
                    }
                    _values = {
                        field: _all_values[field]
                        for field in integrated_apply_fields.value
                    }
                _updated = apply_well_values(
                    integrated_setup_draft,
                    _wells,
                    _values,
                )
                _verb = "Applied values to"
            set_setup_draft(_updated)
            integrated_layout_message = (
                f"{_verb} {len(_wells)} well(s) on plate {_plate}."
            )
        except Exception as exc:
            integrated_layout_error = str(exc)
    return integrated_layout_error, integrated_layout_message


@app.cell
def _(integrated_setup_draft, mo):
    integrated_preview_button = mo.ui.run_button(
        label="Generate plate_setup.xlsx preview",
        kind="success",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    integrated_save_confirm = mo.ui.checkbox(
        label=(
            "I reviewed the current workbook preview and want to create this "
            "experiment folder."
        ),
        disabled=integrated_setup_draft is None,
    )
    integrated_save_button = mo.ui.run_button(
        label="Save experiment setup",
        kind="success",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    return (
        integrated_preview_button,
        integrated_save_button,
        integrated_save_confirm,
    )


@app.cell
def _(
    build_plate_setup_preview,
    integrated_preview_button,
    integrated_setup_draft,
    mo,
):
    integrated_workbook_preview = None
    integrated_preview_error = None
    if integrated_preview_button.value:
        try:
            if integrated_setup_draft is None:
                raise ValueError("Create a setup draft first.")
            with mo.status.spinner(
                title="Building workbook preview",
                subtitle="Generating plate_setup.xlsx from the current layout.",
            ):
                integrated_workbook_preview = build_plate_setup_preview(
                    integrated_setup_draft
                )
        except Exception as exc:
            integrated_preview_error = str(exc)
    return integrated_preview_error, integrated_workbook_preview


@app.cell
def _(
    integrated_save_button,
    integrated_save_confirm,
    integrated_setup_draft,
    integrated_workbook_preview,
    mo,
    save_integrated_setup,
):
    integrated_save_error = None
    integrated_save_result = None
    if integrated_save_button.value:
        try:
            if integrated_setup_draft is None:
                raise ValueError("Create a setup draft first.")
            if integrated_workbook_preview is None:
                raise ValueError("Generate and review the workbook preview first.")
            if (
                integrated_workbook_preview.draft_fingerprint
                != integrated_setup_draft.fingerprint
            ):
                raise ValueError(
                    "The plate layout changed after preview. Generate a fresh "
                    "workbook preview before saving."
                )
            if not integrated_save_confirm.value:
                raise ValueError("Confirm the reviewed workbook preview first.")
            with mo.status.spinner(
                title=f"Saving {integrated_setup_draft.experiment_name}",
                subtitle="Writing the run folder and starter files atomically.",
            ):
                integrated_save_result = save_integrated_setup(
                    integrated_setup_draft
                )
        except Exception as exc:
            integrated_save_error = str(exc)
    return integrated_save_error, integrated_save_result


@app.cell
def _(discover_config_modules, module_catalog_by_key):
    config_modules = discover_config_modules()
    config_module_lookup = module_catalog_by_key(config_modules)
    return config_module_lookup, config_modules


@app.cell
def _(config_modules, mo, modules_for_step):
    def _module_options(step):
        return {
            f"{option.file}.py → {option.module_type}": option.key
            for option in modules_for_step(config_modules, step)
        }

    def _default_label(options, preferred_module):
        for label, key in options.items():
            if key.endswith(f":{preferred_module}"):
                return label
        return next(iter(options), None)

    config_import_options = _module_options("data_import")
    config_transform_options = _module_options("df_transform")
    config_analysis_options = _module_options("data_analysis")
    config_plotting_options = _module_options("plotting")

    config_import_selector = mo.ui.dropdown(
        options=config_import_options,
        value=_default_label(
            config_import_options,
            "extract_2_wavelengths_timeseries_data",
        ),
        allow_select_none=False,
        searchable=True,
        label="1 · Data import",
        full_width=True,
    )
    config_transform_selector = mo.ui.dropdown(
        options=config_transform_options,
        value=_default_label(config_transform_options, "df_transform_data"),
        allow_select_none=False,
        searchable=True,
        label="2 · Dataframe transform",
        full_width=True,
    )
    config_analysis_selector = mo.ui.multiselect(
        options=config_analysis_options,
        value=[],
        label="3 · Data analysis · optional, executes in selection order",
        full_width=True,
    )
    config_plotting_selector = mo.ui.dropdown(
        options=config_plotting_options,
        value=_default_label(config_plotting_options, "plot_lum_graph"),
        allow_select_none=False,
        searchable=True,
        label="4 · Plotting",
        full_width=True,
    )
    config_write_confirm = mo.ui.checkbox(
        label=(
            "Replace this run's master_config.yaml with the validated preview. "
            "Keep the previous file as master_config.before-main-hub.yaml."
        )
    )
    config_write_button = mo.ui.run_button(
        label="Write master_config.yaml",
        kind="success",
        full_width=True,
    )
    return (
        config_analysis_selector,
        config_import_selector,
        config_plotting_selector,
        config_transform_selector,
        config_write_button,
        config_write_confirm,
    )


@app.cell
def _(
    build_master_config_preview,
    config_analysis_selector,
    config_import_selector,
    config_module_lookup,
    config_plotting_selector,
    config_transform_selector,
    selected_run,
):
    config_preview = None
    config_preview_error = None
    if selected_run is not None:
        try:
            config_preview = build_master_config_preview(
                selected_run,
                data_import=config_module_lookup[config_import_selector.value],
                df_transform=config_module_lookup[config_transform_selector.value],
                data_analysis=[
                    config_module_lookup[key]
                    for key in config_analysis_selector.value
                ],
                plotting=config_module_lookup[config_plotting_selector.value],
            )
        except Exception as exc:
            config_preview_error = str(exc)
    config_selected_rows = (
        [option.table_row() for option in config_preview.selections]
        if config_preview is not None
        else []
    )
    return config_preview, config_preview_error, config_selected_rows


@app.cell
def _(config_preview, mo):
    config_preview_editor = mo.ui.code_editor(
        value=config_preview.yaml_text if config_preview is not None else "",
        language="yaml",
        min_height=360,
        max_height=720,
        show_copy_button=True,
        debounce=500,
        label="Editable master_config.yaml draft",
    )
    return (config_preview_editor,)


@app.cell
def _(
    config_preview,
    config_preview_editor,
    parse_master_config_draft,
    selected_run,
):
    config_draft = None
    config_draft_error = None
    if config_preview is not None and selected_run is not None:
        try:
            config_draft = parse_master_config_draft(
                config_preview_editor.value,
                selections=config_preview.selections,
                expected_data_file=f"{selected_run.name}.xlsx",
            )
        except Exception as exc:
            config_draft_error = str(exc)
    return config_draft, config_draft_error


@app.cell
def _(
    config_draft,
    config_write_button,
    config_write_confirm,
    selected_run,
    write_master_config,
):
    config_write_error = None
    config_write_result = None
    if config_write_button.value:
        try:
            if selected_run is None:
                raise ValueError("Select the new experiment run first.")
            if config_draft is None:
                raise ValueError("No valid YAML draft is available.")
            if not config_draft.valid:
                raise ValueError("Resolve the YAML validation errors before writing.")
            if not config_write_confirm.value:
                raise ValueError("Confirm the validated configuration first.")
            config_write_result = write_master_config(
                selected_run,
                config_draft,
            )
        except Exception as exc:
            config_write_error = str(exc)
    return config_write_error, config_write_result


@app.cell
def _(mo, selected_run):
    regenerate_button = mo.ui.run_button(
        label="Regenerate run hub",
        kind="neutral",
        disabled=selected_run is None,
    )
    open_hub_button = mo.ui.run_button(
        label="Open run hub",
        kind="success",
        disabled=selected_run is None or not selected_run.has_hub,
    )
    open_folder_button = mo.ui.run_button(
        label="Open run folder",
        kind="neutral",
        disabled=selected_run is None,
    )
    return open_folder_button, open_hub_button, regenerate_button


@app.cell
def _(
    launch_template_designer,
    mo,
    setup_button,
    setup_name,
    setup_plate_format,
):
    setup_launch = None
    setup_error = None
    if setup_button.value:
        try:
            with mo.status.spinner(
                title="Starting the plate-layout designer",
                subtitle="The desktop window may take a few seconds to appear.",
            ):
                setup_launch = launch_template_designer(
                    setup_name.value,
                    plate_format=int(setup_plate_format.value),
                )
        except Exception as exc:
            setup_error = str(exc)
    return setup_error, setup_launch


@app.cell
def _(
    Path,
    build_pipeline_stdin,
    copy_source_files,
    drive_source_files,
    mo,
    primary_source,
    process_button,
    process_confirm,
    run_pipeline,
    secondary_source,
    selected_run,
):
    pipeline_result = None
    pipeline_error = None
    copied_sources = ()
    if process_button.value:
        try:
            if selected_run is None:
                raise ValueError("Select an experiment before processing.")
            if not process_confirm.value:
                raise ValueError("Confirm the run and source selection first.")

            primary_path = (
                Path(primary_source.value).expanduser().resolve()
                if primary_source.value
                else None
            )
            secondary_path = (
                Path(secondary_source.value).expanduser().resolve()
                if secondary_source.value
                else None
            )
            drive_paths = {path.resolve() for path in drive_source_files}
            selected_drive_sources = []
            if primary_path in drive_paths:
                selected_drive_sources.append(primary_path)
            if secondary_path in drive_paths:
                selected_drive_sources.append(secondary_path)

            if selected_run.requires_two_sources and secondary_path is None:
                raise ValueError(
                    f"{selected_run.import_module} needs both source roles."
                )
            if selected_drive_sources and len(selected_drive_sources) not in {
                1,
                2,
            }:
                raise ValueError("Select one or two Drive source workbooks.")
            if selected_drive_sources and (
                primary_path not in drive_paths
                or (
                    secondary_path is not None
                    and secondary_path not in drive_paths
                )
            ):
                raise ValueError(
                    "Use either Drive sources or existing raw-data files, not both."
                )

            if selected_drive_sources:
                copied_sources = copy_source_files(
                    selected_run,
                    selected_drive_sources,
                    overwrite=True,
                )
                primary_path = copied_sources[0]
                secondary_path = (
                    copied_sources[1] if len(copied_sources) > 1 else None
                )

            pipeline_stdin = build_pipeline_stdin(
                selected_run,
                primary_path,
                secondary_path,
            )
            with mo.status.spinner(
                title=f"Processing {selected_run.name}",
                subtitle="Importing, transforming, analyzing, plotting, and reporting.",
            ):
                pipeline_result = run_pipeline(
                    selected_run,
                    stdin_text=pipeline_stdin,
                )
        except Exception as exc:
            pipeline_error = str(exc)
    return copied_sources, pipeline_error, pipeline_result


@app.cell
def _(mo, regenerate_button, regenerate_report, selected_run):
    report_result = None
    report_error = None
    if regenerate_button.value:
        try:
            if selected_run is None:
                raise ValueError("Select an experiment first.")
            with mo.status.spinner(
                title=f"Regenerating {selected_run.name}",
                subtitle="Reading the persisted artifacts without rerunning analysis.",
            ):
                report_result = regenerate_report(selected_run)
        except Exception as exc:
            report_error = str(exc)
    return report_error, report_result


@app.cell
def _(
    open_folder_button,
    open_hub_button,
    open_local_path,
    selected_run,
):
    open_error = None
    open_message = None
    if open_hub_button.value:
        try:
            if selected_run is None:
                raise ValueError("Select an experiment first.")
            open_local_path(selected_run.hub_path)
            open_message = f"Opened {selected_run.hub_path.name}."
        except Exception as exc:
            open_error = str(exc)
    elif open_folder_button.value:
        try:
            if selected_run is None:
                raise ValueError("Select an experiment first.")
            open_local_path(selected_run.path)
            open_message = f"Opened {selected_run.name}."
        except Exception as exc:
            open_error = str(exc)
    return open_error, open_message


@app.cell
def _(mo):
    def render_command_feedback(result, error, label):
        if error:
            return mo.callout(error, kind="danger")
        if result is None:
            return mo.md("")
        summary = (
            f"**{label} {'completed' if result.succeeded else 'failed'}**  \n"
            f"Exit code: `{result.returncode}` · "
            f"Duration: `{result.duration_seconds:.1f} s`"
        )
        return mo.vstack(
            [
                mo.callout(
                    summary,
                    kind="success" if result.succeeded else "danger",
                ),
                mo.accordion(
                    {"Console log": mo.plain_text(result.output or "(No output)")},
                    lazy=True,
                ),
            ],
            gap=0.75,
        )

    return (render_command_feedback,)


@app.cell
def _(
    integrated_apply_button,
    integrated_apply_fields,
    integrated_clear_button,
    integrated_clone_source,
    integrated_condition,
    integrated_control,
    integrated_default_plate_type,
    integrated_initialize_button,
    integrated_initialize_error,
    integrated_initialize_message,
    integrated_layout_error,
    integrated_layout_message,
    integrated_parameter_1,
    integrated_parameter_1_units,
    integrated_parameter_1_value,
    integrated_parameter_2,
    integrated_parameter_2_units,
    integrated_parameter_2_value,
    integrated_plate_count,
    integrated_plate_format,
    integrated_plate_grid,
    integrated_plate_selector,
    integrated_plate_type,
    integrated_plate_type_button,
    integrated_preview_button,
    integrated_preview_error,
    integrated_proposal_error,
    integrated_reference,
    integrated_replicate,
    integrated_reporter,
    integrated_save_button,
    integrated_save_confirm,
    integrated_save_error,
    integrated_save_result,
    integrated_selection,
    integrated_setup_date,
    integrated_setup_draft,
    integrated_setup_family,
    integrated_setup_mode,
    integrated_setup_proposal,
    integrated_well_preset,
    integrated_workbook_preview,
    mo,
):
    if integrated_proposal_error:
        _proposal_notice = mo.callout(integrated_proposal_error, kind="warn")
    elif integrated_setup_proposal is None:
        _proposal_notice = mo.md("")
    else:
        _source_note = (
            f" Cloning `{integrated_setup_proposal.source_path.name}`."
            if integrated_setup_proposal.source_path is not None
            else ""
        )
        _proposal_notice = mo.callout(
            (
                f"Next run: **{integrated_setup_proposal.experiment_name}** "
                f"(replicate {integrated_setup_proposal.replicate})."
                f"{_source_note}"
            ),
            kind="info",
        )

    if integrated_initialize_error:
        _initialize_notice = mo.callout(
            integrated_initialize_error,
            kind="danger",
        )
    elif integrated_initialize_message:
        _initialize_notice = mo.callout(
            integrated_initialize_message,
            kind="success",
        )
    else:
        _initialize_notice = mo.md("")

    _source_control = (
        integrated_clone_source
        if integrated_setup_mode.value == "clone"
        else mo.md("")
    )
    _new_plate_controls = (
        mo.hstack(
            [
                integrated_plate_format,
                integrated_plate_count,
                integrated_default_plate_type,
            ],
            widths="equal",
            align="end",
            wrap=True,
            gap=1,
        )
        if integrated_setup_mode.value == "new"
        else mo.callout(
            "Plate format, plate types, and well assignments will be copied "
            "from the selected run and can be edited before saving.",
            kind="info",
        )
    )

    if integrated_setup_draft is None:
        _draft_summary = mo.callout(
            "Choose a starting point and create a draft to unlock the plate editor.",
            kind="warn",
        )
    else:
        _draft_summary = mo.hstack(
            [
                mo.stat(
                    integrated_setup_draft.experiment_name,
                    label="Draft run",
                ),
                mo.stat(
                    f"{integrated_setup_draft.plate_format}-well",
                    label="Plate format",
                ),
                mo.stat(
                    str(integrated_setup_draft.num_plates),
                    label="Plates",
                    caption=(
                        "Cloned layout"
                        if integrated_setup_draft.mode == "clone"
                        else "New layout"
                    ),
                ),
            ],
            widths="equal",
            wrap=True,
            gap=1,
        )

    if integrated_layout_error:
        _layout_notice = mo.callout(integrated_layout_error, kind="danger")
    elif integrated_layout_message:
        _layout_notice = mo.callout(
            integrated_layout_message,
            kind="success",
        )
    else:
        _layout_notice = mo.md("")

    _layout_editor = mo.vstack(
        [
            mo.md(
                "### Plate layout\n"
                "Select cells in the plate table, choose only the fields you "
                "want to change, and apply them as a batch. Existing values in "
                "unselected fields are preserved when cloning."
            ),
            mo.hstack(
                [
                    integrated_plate_selector,
                    integrated_plate_type,
                    integrated_plate_type_button,
                ],
                widths=[1, 1, 1],
                align="end",
                wrap=True,
                gap=1,
            ),
            integrated_plate_grid,
            integrated_well_preset,
            integrated_apply_fields,
            mo.hstack(
                [
                    integrated_condition,
                    integrated_reporter,
                    integrated_selection,
                    integrated_replicate,
                ],
                widths="equal",
                align="end",
                wrap=True,
                gap=1,
            ),
            mo.hstack(
                [
                    integrated_parameter_1,
                    integrated_parameter_1_value,
                    integrated_parameter_1_units,
                ],
                widths="equal",
                align="end",
                wrap=True,
                gap=1,
            ),
            mo.hstack(
                [
                    integrated_parameter_2,
                    integrated_parameter_2_value,
                    integrated_parameter_2_units,
                ],
                widths="equal",
                align="end",
                wrap=True,
                gap=1,
            ),
            mo.hstack(
                [integrated_control, integrated_reference],
                widths="equal",
                align="end",
                wrap=True,
                gap=1,
            ),
            mo.hstack(
                [integrated_apply_button, integrated_clear_button],
                widths="equal",
                wrap=True,
                gap=1,
            ),
            _layout_notice,
        ],
        gap=1,
    )

    if integrated_preview_error:
        _preview_content = mo.callout(integrated_preview_error, kind="danger")
    elif integrated_workbook_preview is None:
        _preview_content = mo.callout(
            "Generate a preview after the plate layout is ready. Saving is "
            "blocked until the current draft has been previewed.",
            kind="info",
        )
    else:
        _sheet_tables = {
            sheet.name: mo.ui.table(
                list(sheet.rows),
                selection=None,
                pagination=False,
                show_column_summaries=False,
                show_data_types=False,
                show_download=False,
                show_search=False,
                wrapped_columns=[
                    key
                    for key in sheet.rows[0]
                    if key != "Row"
                ],
                freeze_columns_left=["Row"],
                label=f"{sheet.name} worksheet preview",
            )
            for sheet in integrated_workbook_preview.sheets
        }
        _preview_content = mo.vstack(
            [
                mo.callout(
                    (
                        "Preview generated from the current draft as "
                        f"`{integrated_workbook_preview.workbook_path.name}`."
                    ),
                    kind="success",
                ),
                mo.accordion(_sheet_tables, lazy=False),
            ],
            gap=1,
        )

    if integrated_save_error:
        _save_notice = mo.callout(integrated_save_error, kind="danger")
    elif integrated_save_result is not None:
        _clone_note = (
            f" Layout and configuration cloned from "
            f"`{integrated_save_result.cloned_from.name}`."
            if integrated_save_result.cloned_from is not None
            else ""
        )
        _save_notice = mo.callout(
            (
                f"Created `{integrated_save_result.run_path.name}` with "
                "`template.xlsx`, `plate_setup.xlsx`, `master_config.yaml`, "
                f"and `gen_template_info.yaml`.{_clone_note} Refresh the "
                "experiment list to select it and finish the YAML configuration."
            ),
            kind="success",
        )
    else:
        _save_notice = mo.md("")

    integrated_setup_panel = mo.vstack(
        [
            mo.md(
                "## Integrated experiment setup\n"
                "Start a family from scratch or inherit a previous family's "
                "layout. The next replicate is selected across all matching "
                "runs, regardless of run date."
            ),
            integrated_setup_mode,
            mo.hstack(
                [integrated_setup_date, integrated_setup_family],
                widths="equal",
                align="end",
                wrap=True,
                gap=1,
            ),
            _source_control,
            _new_plate_controls,
            _proposal_notice,
            integrated_initialize_button,
            _initialize_notice,
            _draft_summary,
            _layout_editor,
            mo.md("### Workbook preview"),
            integrated_preview_button,
            _preview_content,
            integrated_save_confirm,
            integrated_save_button,
            _save_notice,
        ],
        gap=1,
    )
    return (integrated_setup_panel,)


@app.cell
def _(
    config_analysis_selector,
    config_draft,
    config_draft_error,
    config_import_selector,
    config_plotting_selector,
    config_preview_editor,
    config_preview_error,
    config_selected_rows,
    config_transform_selector,
    config_write_button,
    config_write_confirm,
    config_write_error,
    config_write_result,
    copied_sources,
    drive_source_files,
    integrated_setup_panel,
    mo,
    open_error,
    open_folder_button,
    open_hub_button,
    open_message,
    pipeline_error,
    pipeline_result,
    primary_source,
    process_button,
    process_confirm,
    refresh_runs,
    regenerate_button,
    render_command_feedback,
    report_error,
    report_result,
    run_rows,
    run_selector,
    secondary_source,
    selected_run,
    setup_button,
    setup_error,
    setup_launch,
    setup_name,
    setup_plate_format,
    workflow_tabs,
):
    if selected_run is None:
        selected_summary = mo.callout(
            "No experiment folders were found. Start by creating a new run.",
            kind="warn",
        )
    else:
        selected_summary = mo.hstack(
            [
                mo.stat(selected_run.status, label="Run status"),
                mo.stat(
                    str(len(selected_run.raw_files)),
                    label="Raw workbooks",
                    caption=(
                        f"{selected_run.minimum_raw_files} required by this importer"
                    ),
                ),
                mo.stat(
                    "Available" if selected_run.has_hub else "Not generated",
                    label="Run hub",
                ),
            ],
            widths="equal",
            gap=1,
        )

    setup_feedback = (
        mo.callout(setup_error, kind="danger")
        if setup_error
        else (
            mo.callout(
                (
                    f"Designer launched as process `{setup_launch.pid}`. "
                    f"After generating the run folder, use **Refresh experiment list**."
                ),
                kind="success",
            )
            if setup_launch
            else mo.md("")
        )
    )
    if config_preview_error:
        config_validation = mo.callout(config_preview_error, kind="danger")
    elif config_draft_error:
        config_validation = mo.callout(config_draft_error, kind="danger")
    elif config_draft is None:
        config_validation = mo.callout(
            "Select an experiment to build its configuration.",
            kind="warn",
        )
    elif config_draft.valid:
        config_validation = mo.callout(
            "The edited draft satisfies the current master_main.py module and key contract.",
            kind="success",
        )
    else:
        config_validation = mo.vstack(
            [
                mo.callout(
                    "Resolve the configuration errors before writing.",
                    kind="danger",
                ),
                mo.ui.table(
                    [
                        {
                            "Severity": issue.severity,
                            "Path": issue.path,
                            "Message": issue.message,
                        }
                        for issue in config_draft.issues
                    ],
                    selection=None,
                    pagination=False,
                    show_column_summaries=False,
                    show_data_types=False,
                    show_download=False,
                    label="Configuration validation",
                ),
            ],
            gap=0.75,
        )
    if config_write_error:
        config_write_feedback = mo.callout(config_write_error, kind="danger")
    elif config_write_result is None:
        config_write_feedback = mo.md("")
    elif config_write_result.changed:
        backup_note = (
            f" Previous config saved as `{config_write_result.backup_path.name}`."
            if config_write_result.backup_path is not None
            else ""
        )
        config_write_feedback = mo.callout(
            f"Wrote `{config_write_result.config_path.name}`.{backup_note}",
            kind="success",
        )
    else:
        config_write_feedback = mo.callout(
            "`master_config.yaml` already matches this edited draft.",
            kind="info",
        )
    config_selection_table = (
        mo.ui.table(
            config_selected_rows,
            selection=None,
            pagination=False,
            show_column_summaries=False,
            show_data_types=False,
            show_download=False,
            label="Selected configuration modules",
        )
        if config_selected_rows
        else mo.md("")
    )
    config_builder_panel = mo.vstack(
        [
            mo.md(
                "### Build `master_config.yaml`\n"
                "Choose canonical step modules for the selected experiment. Analysis "
                "is optional and may contain multiple modules; an empty selection "
                "writes `enabled: false`. Choose modules first, then edit their "
                "parameters in YAML. Changing a module selection regenerates the "
                "draft. The starting draft inherits the run's generated plate format "
                "and preserves its reporting settings."
            ),
            mo.hstack(
                [config_import_selector, config_transform_selector],
                widths="equal",
                align="end",
                wrap=True,
                gap=1,
            ),
            config_analysis_selector,
            config_plotting_selector,
            config_selection_table,
            config_preview_editor,
            config_validation,
            config_write_confirm,
            config_write_button,
            config_write_feedback,
        ],
        gap=1,
    )
    setup_panel = mo.vstack(
        [
            integrated_setup_panel,
            mo.md("---"),
            config_builder_panel,
            mo.md("---"),
            mo.accordion(
                {
                    "Legacy desktop plate-layout designer": mo.vstack(
                        [
                            mo.md(
                                "Use the original `gen_template.py` desktop "
                                "interface when you need its clipboard workflow "
                                "or want to compare behavior."
                            ),
                            mo.hstack(
                                [setup_name, setup_plate_format],
                                widths=[2, 1],
                                align="end",
                                wrap=True,
                                gap=1,
                            ),
                            setup_button,
                            setup_feedback,
                        ],
                        gap=1,
                    )
                },
                lazy=True,
            ),
        ],
        gap=1,
    )

    source_note = (
        f"{len(drive_source_files)} date-matched Drive workbook(s) found."
        if selected_run is not None
        else "Select an experiment to inspect source files."
    )
    copied_note = (
        mo.callout(
            "Copied: " + ", ".join(path.name for path in copied_sources),
            kind="info",
        )
        if copied_sources
        else mo.md("")
    )
    process_panel = mo.vstack(
        [
            mo.md(
                "### Process an existing run\n"
                f"{source_note} The primary Drive source is copied as the run name; "
                "the secondary source keeps its original filename. For two-source "
                "importers, the selected roles are also supplied to their terminal "
                "prompts."
            ),
            mo.hstack(
                [primary_source, secondary_source],
                widths="equal",
                align="end",
                wrap=True,
                gap=1,
            ),
            process_confirm,
            process_button,
            copied_note,
            render_command_feedback(
                pipeline_result,
                pipeline_error,
                "Pipeline",
            ),
        ],
        gap=1,
    )

    browse_notice = (
        mo.callout(open_error, kind="danger")
        if open_error
        else (
            mo.callout(open_message, kind="success")
            if open_message
            else mo.md("")
        )
    )
    run_table = (
        mo.ui.table(
            run_rows,
            selection=None,
            pagination=True,
            page_size=12,
            show_column_summaries=False,
            show_data_types=False,
            show_download=False,
            label="Discovered experiment runs",
        )
        if run_rows
        else mo.callout("No experiment folders found.", kind="warn")
    )
    browse_panel = mo.vstack(
        [
            mo.md(
                "### Browse completed runs\n"
                "Open the portable run-local hub, reveal the experiment folder, or "
                "rebuild only the report from files already on disk."
            ),
            mo.hstack(
                [open_hub_button, open_folder_button, regenerate_button],
                justify="start",
                wrap=True,
                gap=0.75,
            ),
            browse_notice,
            render_command_feedback(
                report_result,
                report_error,
                "Report regeneration",
            ),
            run_table,
        ],
        gap=1,
    )

    workflow_panels = {
        "1 · Set up a new run": setup_panel,
        "2 · Process a run": process_panel,
        "3 · Browse results": browse_panel,
    }
    active_panel = workflow_panels.get(workflow_tabs.value, setup_panel)

    mo.vstack(
        [
            mo.md(
                "# Experiment main hub\n"
                "Choose a starting point, keep the selected run visible, and use the "
                "run-local HTML hub as the durable output."
            ),
            mo.hstack(
                [run_selector, refresh_runs],
                widths=[1, 0],
                align="end",
                wrap=True,
                gap=1,
            ),
            selected_summary,
            workflow_tabs,
            active_panel,
        ],
        gap=1.25,
    )
    return


if __name__ == "__main__":
    app.run()
