#!/usr/bin/env python3
"""Local Marimo control surface for experiment setup, processing, and browsing."""

import marimo

__generated_with = "0.23.14"
app = marimo.App(width="full")


@app.cell
def _():
    import html as html_lib
    import re
    from datetime import datetime
    from pathlib import Path

    import marimo as mo

    from functions.pipeline_stages import STAGE_LABELS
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
        PLATE_GEOMETRIES,
        PLATE_TYPE_OPTIONS,
        REFERENCE_OPTIONS,
        SELECTION_OPTIONS,
        apply_well_values,
        build_layout_clipboard,
        build_plate_setup_preview,
        clear_wells,
        create_setup_draft,
        load_existing_master_config,
        load_existing_setup_draft,
        paste_layout_clipboard,
        plate_widget_cells,
        propose_setup,
        remove_setup_plate,
        resize_setup_plates,
        save_integrated_setup,
        selected_well_targets,
        selected_well_values,
        set_plate_type,
    )
    from functions.main_hub.plate_widget import PlateLayoutWidget
    from functions.main_hub.job_manager import (
        cancel_pipeline_job,
        enqueue_pipeline_job,
        list_pipeline_jobs,
        read_pipeline_job_log,
    )
    from functions.main_hub.controller import (
        build_selective_pipeline_plan,
        discover_runs,
        launch_template_designer,
        matching_source_files,
        open_local_path,
        regenerate_report,
    )
    from functions.main_hub.plot_workspace import (
        build_plot_config_draft,
        compare_plot_version,
        embedded_report_revision,
        generate_plot_svg,
        list_plot_versions,
        list_svg_plot_downloads,
        plotting_params_yaml,
        prepare_embedded_report,
    )

    return (
        Path,
        STAGE_LABELS,
        BLANK_PRESET,
        CONTROL_OPTIONS,
        LAYOUT_FIELDS,
        PLATE_GEOMETRIES,
        PLATE_TYPE_OPTIONS,
        PlateLayoutWidget,
        REFERENCE_OPTIONS,
        SELECTION_OPTIONS,
        apply_well_values,
        build_plot_config_draft,
        build_master_config_preview,
        build_layout_clipboard,
        build_plate_setup_preview,
        build_selective_pipeline_plan,
        cancel_pipeline_job,
        clear_wells,
        compare_plot_version,
        create_setup_draft,
        datetime,
        discover_config_modules,
        discover_runs,
        enqueue_pipeline_job,
        embedded_report_revision,
        generate_plot_svg,
        html_lib,
        launch_template_designer,
        load_existing_master_config,
        load_existing_setup_draft,
        list_plot_versions,
        list_svg_plot_downloads,
        matching_source_files,
        mo,
        module_catalog_by_key,
        modules_for_step,
        open_local_path,
        parse_master_config_draft,
        paste_layout_clipboard,
        plate_widget_cells,
        plotting_params_yaml,
        prepare_embedded_report,
        propose_setup,
        re,
        regenerate_report,
        read_pipeline_job_log,
        remove_setup_plate,
        resize_setup_plates,
        save_integrated_setup,
        selected_well_targets,
        selected_well_values,
        set_plate_type,
        list_pipeline_jobs,
        write_master_config,
    )


@app.cell
def _(mo):
    get_selected_job_id, set_selected_job_id = mo.state(None)
    return get_selected_job_id, set_selected_job_id


@app.cell
def _(mo):
    get_embedded_report, set_embedded_report = mo.state(
        (None, "", None, ())
    )
    get_plot_params_state, set_plot_params_state = mo.state((None, ""))
    get_plot_versions_state, set_plot_versions_state = mo.state(
        (None, (), ())
    )
    return (
        get_embedded_report,
        get_plot_params_state,
        get_plot_versions_state,
        set_embedded_report,
        set_plot_params_state,
        set_plot_versions_state,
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
    results_tabs = mo.ui.tabs(
        {
            "Run hub": "",
            "Rerun graphs": "",
            "Compare & restore": "",
            "Runs": "",
        },
        value="Run hub",
        lazy=False,
    )
    return (results_tabs,)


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
def _(list_svg_plot_downloads, mo, selected_run):
    svg_download_error = None
    try:
        svg_plot_downloads = (
            list_svg_plot_downloads(selected_run)
            if selected_run is not None
            else ()
        )
    except Exception as exc:
        svg_download_error = str(exc)
        svg_plot_downloads = ()
    _svg_options = {
        download.label: download.id
        for download in svg_plot_downloads
    }
    svg_plot_selector = mo.ui.dropdown(
        options=_svg_options,
        value=next(iter(_svg_options), None),
        allow_select_none=not bool(_svg_options),
        searchable=True,
        label="Graph to export",
        full_width=True,
        disabled=not _svg_options,
    )
    return svg_download_error, svg_plot_downloads, svg_plot_selector


@app.cell
def _(
    generate_plot_svg,
    mo,
    selected_run,
    svg_plot_downloads,
    svg_plot_selector,
):
    _selected_svg_plot = next(
        (
            download
            for download in svg_plot_downloads
            if download.id == svg_plot_selector.value
        ),
        None,
    )

    def _generate_selected_svg():
        if selected_run is None or _selected_svg_plot is None:
            raise ValueError("Select an indexed graph to export.")
        svg_path = generate_plot_svg(
            selected_run,
            _selected_svg_plot.id,
        )
        return svg_path.read_bytes()

    svg_download_button = mo.download(
        data=_generate_selected_svg,
        filename=(
            _selected_svg_plot.svg_path.name
            if _selected_svg_plot is not None
            else "plot.svg"
        ),
        mimetype="image/svg+xml",
        disabled=selected_run is None or _selected_svg_plot is None,
        label="Generate & download selected SVG",
    )
    return (svg_download_button,)


@app.cell
def _(mo, selected_run):
    reload_plot_params_button = mo.ui.run_button(
        label="Reload plotting parameters",
        kind="neutral",
        disabled=selected_run is None,
    )
    plot_rerun_confirm = mo.ui.checkbox(
        label=(
            "Queue this plotting configuration. The current configuration and "
            "graph set will be versioned before the worker applies it."
        )
    )
    return plot_rerun_confirm, reload_plot_params_button


@app.cell
def _(
    get_plot_params_state,
    plotting_params_yaml,
    reload_plot_params_button,
    selected_run,
    set_plot_params_state,
):
    plot_params_error = None
    plot_params_state = get_plot_params_state()
    if selected_run is None:
        plot_params_state = (None, "")
    elif (
        plot_params_state[0] != selected_run.name
        or reload_plot_params_button.value
    ):
        try:
            plot_params_state = (
                selected_run.name,
                plotting_params_yaml(selected_run),
            )
            set_plot_params_state(plot_params_state)
        except Exception as exc:
            plot_params_error = str(exc)
            plot_params_state = (selected_run.name, "")
    return plot_params_error, plot_params_state


@app.cell
def _(mo, plot_params_state, selected_run, set_plot_params_state):
    _selected_name = selected_run.name if selected_run is not None else None
    plot_params_editor = mo.ui.code_editor(
        value=plot_params_state[1],
        language="yaml",
        min_height=320,
        max_height=720,
        show_copy_button=True,
        debounce=500,
        label="Editable plotting.params",
        disabled=selected_run is None,
        on_change=lambda value: set_plot_params_state(
            (_selected_name, value)
        ),
    )
    return (plot_params_editor,)


@app.cell
def _(build_plot_config_draft, plot_params_editor, selected_run):
    plot_config_draft = None
    plot_config_draft_error = None
    if selected_run is not None and plot_params_editor.value.strip():
        try:
            plot_config_draft = build_plot_config_draft(
                selected_run,
                plot_params_editor.value,
            )
        except Exception as exc:
            plot_config_draft_error = str(exc)
    return plot_config_draft, plot_config_draft_error


@app.cell
def _(build_selective_pipeline_plan, selected_run):
    plot_rerun_plan = (
        build_selective_pipeline_plan(
            selected_run,
            stage="plotting",
            include_downstream=True,
            use_recommendation=False,
        )
        if selected_run is not None
        else None
    )
    return (plot_rerun_plan,)


@app.cell
def _(
    mo,
    plot_config_draft,
    plot_rerun_confirm,
    plot_rerun_plan,
    selected_run,
):
    queue_plot_rerun_button = mo.ui.run_button(
        label="Queue all graphs → refresh report",
        kind="success",
        full_width=True,
        disabled=(
            selected_run is None
            or plot_config_draft is None
            or not plot_config_draft.valid
            or not plot_config_draft.changed
            or not plot_rerun_confirm.value
            or plot_rerun_plan is None
            or not plot_rerun_plan.ready
        ),
    )
    return (queue_plot_rerun_button,)


@app.cell
def _(
    enqueue_pipeline_job,
    notify_long_jobs,
    plot_config_draft,
    plot_rerun_plan,
    queue_plot_rerun_button,
    selected_run,
):
    plot_rerun_error = None
    plot_rerun_job = None
    if queue_plot_rerun_button.value:
        try:
            if (
                selected_run is None
                or plot_config_draft is None
                or plot_rerun_plan is None
                or not plot_rerun_plan.ready
            ):
                raise ValueError("Select a run and build a valid plotting draft.")
            plot_rerun_job = enqueue_pipeline_job(
                selected_run,
                stages=plot_rerun_plan.stages,
                config_text=plot_config_draft.config_text,
                notify_when_complete=notify_long_jobs.value,
            )
        except Exception as exc:
            plot_rerun_error = str(exc)
    return plot_rerun_error, plot_rerun_job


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
            "I reviewed the selected run, execution plan, and any source roles. "
            "When Import runs, Drive files may replace same-named raw_data files."
        )
    )
    pipeline_execution_mode = mo.ui.radio(
        options={
            "Recommended rerun": "recommended",
            "Selected stage + downstream": "downstream",
            "Selected stage only": "only",
        },
        value="Recommended rerun",
        inline=True,
        label="Execution scope",
    )
    pipeline_stage_selector = mo.ui.dropdown(
        options={
            "Import": "data_import",
            "Transform": "df_transform",
            "Analysis": "data_analysis",
            "Plotting": "plotting",
            "Reporting": "reporting",
        },
        value="Plotting",
        allow_select_none=False,
        label="Selected or changed stage",
        full_width=True,
    )
    notify_long_jobs = mo.ui.checkbox(
        value=True,
        label=(
            "Send a macOS notification when a queued job taking at least "
            "60 seconds finishes."
        ),
    )
    return (
        notify_long_jobs,
        pipeline_execution_mode,
        pipeline_stage_selector,
        primary_source,
        process_confirm,
        secondary_source,
    )


@app.cell
def _(
    cancel_job_button,
    cancel_job_error,
    cancel_job_result,
    build_selective_pipeline_plan,
    pipeline_execution_mode,
    pipeline_stage_selector,
    selected_run,
):
    pipeline_plan = (
        build_selective_pipeline_plan(
            selected_run,
            stage=pipeline_stage_selector.value,
            include_downstream=(
                pipeline_execution_mode.value == "downstream"
            ),
            use_recommendation=(
                pipeline_execution_mode.value == "recommended"
            ),
        )
        if selected_run is not None
        else None
    )
    return (pipeline_plan,)


@app.cell
def _(STAGE_LABELS, mo, pipeline_plan, selected_run):
    _plan_labels = (
        " → ".join(STAGE_LABELS[stage] for stage in pipeline_plan.stages)
        if pipeline_plan is not None and pipeline_plan.stages
        else "No runnable stages"
    )
    process_button = mo.ui.run_button(
        label=f"Queue: {_plan_labels}",
        kind="success",
        full_width=True,
        disabled=(
            selected_run is None
            or pipeline_plan is None
            or not pipeline_plan.ready
        ),
    )
    return (process_button,)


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
    get_setup_checked_fields, set_setup_checked_fields = mo.state(())
    get_setup_clipboard, set_setup_clipboard = mo.state(None)
    get_setup_clipboard_feedback, set_setup_clipboard_feedback = mo.state(None)
    get_setup_config_text, set_setup_config_text = mo.state("")
    get_setup_draft, set_setup_draft = mo.state(None)
    get_setup_keyboard_nonce, set_setup_keyboard_nonce = mo.state(
        None,
        allow_self_loops=True,
    )
    get_setup_plate, set_setup_plate = mo.state(1)
    get_setup_selection, set_setup_selection = mo.state(())
    return (
        get_setup_checked_fields,
        get_setup_clipboard,
        get_setup_clipboard_feedback,
        get_setup_config_text,
        get_setup_draft,
        get_setup_keyboard_nonce,
        get_setup_plate,
        get_setup_selection,
        set_setup_checked_fields,
        set_setup_clipboard,
        set_setup_clipboard_feedback,
        set_setup_config_text,
        set_setup_draft,
        set_setup_keyboard_nonce,
        set_setup_plate,
        set_setup_selection,
    )


@app.cell
def _(datetime, mo):
    integrated_setup_mode = mo.ui.radio(
        options={
            "Start a new family": "new",
            "Clone a previous family": "clone",
            "Edit a current run": "edit",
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
    _editable_runs = [
        record
        for record in _cloneable_runs
        if (record.path / "master_config.yaml").is_file()
    ]
    integrated_clone_options = {
        record.name: str(record.path)
        for record in _cloneable_runs
    }
    integrated_edit_options = {
        record.name: str(record.path)
        for record in _editable_runs
    }
    _default_clone = next(iter(integrated_clone_options), None)
    _default_edit = next(iter(integrated_edit_options), None)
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
    integrated_edit_source = mo.ui.dropdown(
        options=integrated_edit_options,
        value=_default_edit,
        allow_select_none=False,
        searchable=True,
        label="Current run to edit in place",
        full_width=True,
        disabled=(
            integrated_setup_mode.value != "edit"
            or not integrated_edit_options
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
        disabled=integrated_setup_mode.value == "edit",
    )
    integrated_plate_format = mo.ui.dropdown(
        options=["6", "12", "24", "48", "96"],
        value="96",
        label="Plate format",
        full_width=True,
        disabled=integrated_setup_mode.value != "new",
    )
    integrated_plate_count = mo.ui.number(
        start=1,
        stop=8,
        step=1,
        value=1,
        label="Number of plates",
        full_width=True,
        disabled=integrated_setup_mode.value != "new",
    )
    integrated_default_plate_type = mo.ui.dropdown(
        options=["Exposure", "Readout"],
        value="Exposure",
        label="Default plate type",
        full_width=True,
        disabled=integrated_setup_mode.value != "new",
    )
    integrated_initialize_button = mo.ui.run_button(
        label=(
            "Load run for editing"
            if integrated_setup_mode.value == "edit"
            else "Create editable setup draft"
        ),
        kind="success",
        full_width=True,
    )
    return (
        integrated_clone_source,
        integrated_default_plate_type,
        integrated_edit_source,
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
    if integrated_setup_mode.value != "edit":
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
    Path,
    create_setup_draft,
    integrated_default_plate_type,
    integrated_edit_source,
    integrated_initialize_button,
    integrated_plate_count,
    integrated_plate_format,
    integrated_setup_proposal,
    integrated_setup_mode,
    load_existing_master_config,
    load_existing_setup_draft,
    set_setup_checked_fields,
    set_setup_clipboard_feedback,
    set_setup_config_text,
    set_setup_draft,
    set_setup_plate,
    set_setup_selection,
):
    integrated_initialize_error = None
    integrated_initialize_message = None
    if integrated_initialize_button.value:
        try:
            if integrated_setup_mode.value == "edit":
                if not integrated_edit_source.value:
                    raise ValueError("Choose a current run to edit.")
                _edit_path = Path(integrated_edit_source.value)
                _draft = load_existing_setup_draft(_edit_path)
                set_setup_config_text(
                    load_existing_master_config(_edit_path)
                )
            else:
                if integrated_setup_proposal is None:
                    raise ValueError(
                        "Resolve the setup details before creating a draft."
                    )
                _draft = create_setup_draft(
                    integrated_setup_proposal,
                    plate_format=int(integrated_plate_format.value),
                    num_plates=int(integrated_plate_count.value),
                    default_plate_type=integrated_default_plate_type.value,
                )
                set_setup_config_text("")
            set_setup_draft(_draft)
            set_setup_checked_fields(())
            set_setup_clipboard_feedback(None)
            set_setup_plate(1)
            set_setup_selection(())
            integrated_initialize_message = (
                f"Loaded {_draft.experiment_name} for "
                f"{'in-place editing' if _draft.mode == 'edit' else 'setup'}."
            )
        except Exception as exc:
            integrated_initialize_error = str(exc)
    return integrated_initialize_error, integrated_initialize_message


@app.cell
def _(get_setup_draft):
    integrated_setup_draft = get_setup_draft()
    return (integrated_setup_draft,)


@app.cell
def _(get_setup_config_text, mo):
    integrated_edit_config_editor = mo.ui.code_editor(
        value=get_setup_config_text(),
        language="yaml",
        min_height=360,
        max_height=720,
        show_copy_button=True,
        debounce=500,
        label="Editable master_config.yaml",
    )
    return (integrated_edit_config_editor,)


@app.cell
def _(
    integrated_edit_config_editor,
    integrated_setup_draft,
    parse_master_config_draft,
):
    integrated_edit_config_draft = None
    integrated_edit_config_error = None
    if (
        integrated_setup_draft is not None
        and integrated_setup_draft.mode == "edit"
    ):
        try:
            integrated_edit_config_draft = parse_master_config_draft(
                integrated_edit_config_editor.value,
                expected_data_file=(
                    f"{integrated_setup_draft.experiment_name}.xlsx"
                ),
            )
        except Exception as exc:
            integrated_edit_config_error = str(exc)
    return integrated_edit_config_draft, integrated_edit_config_error


@app.cell
def _(
    get_setup_plate,
    integrated_setup_draft,
    mo,
    set_setup_plate,
    set_setup_selection,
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
    def _select_plate(value):
        set_setup_plate(value)
        set_setup_selection(())

    integrated_plate_selector = mo.ui.dropdown(
        options=_plate_options,
        value=_plate_label,
        allow_select_none=False,
        label="Plate to edit",
        on_change=_select_plate,
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    return (integrated_plate_selector,)


@app.cell
def _(PLATE_TYPE_OPTIONS, integrated_setup_draft, mo):
    integrated_new_plate_type = mo.ui.dropdown(
        options=list(PLATE_TYPE_OPTIONS),
        value="Exposure",
        label="New plate type",
        full_width=True,
        disabled=(
            integrated_setup_draft is None
            or integrated_setup_draft.num_plates >= 8
        ),
    )
    integrated_add_plate_button = mo.ui.run_button(
        label="Add plate",
        kind="success",
        full_width=True,
        disabled=(
            integrated_setup_draft is None
            or integrated_setup_draft.num_plates >= 8
        ),
    )
    integrated_remove_plate_button = mo.ui.run_button(
        label="Remove selected plate",
        kind="danger",
        full_width=True,
        disabled=(
            integrated_setup_draft is None
            or integrated_setup_draft.num_plates <= 1
        ),
    )
    return (
        integrated_add_plate_button,
        integrated_new_plate_type,
        integrated_remove_plate_button,
    )


@app.cell
def _(
    integrated_add_plate_button,
    integrated_new_plate_type,
    integrated_remove_plate_button,
    integrated_plate_selector,
    integrated_setup_draft,
    remove_setup_plate,
    resize_setup_plates,
    set_setup_draft,
    set_setup_plate,
    set_setup_selection,
):
    integrated_plate_resize_error = None
    integrated_plate_resize_message = None
    try:
        if integrated_add_plate_button.value:
            if integrated_setup_draft is None:
                raise ValueError("Create or load a setup draft first.")
            _updated = resize_setup_plates(
                integrated_setup_draft,
                integrated_setup_draft.num_plates + 1,
                default_plate_type=integrated_new_plate_type.value,
            )
            set_setup_draft(_updated)
            set_setup_plate(_updated.num_plates)
            set_setup_selection(())
            integrated_plate_resize_message = (
                f"Added blank Plate {_updated.num_plates} "
                f"({_updated.plate_types[-1]})."
            )
        elif integrated_remove_plate_button.value:
            if integrated_setup_draft is None:
                raise ValueError("Create or load a setup draft first.")
            if integrated_setup_draft.num_plates <= 1:
                raise ValueError("A layout must contain at least one plate.")
            _removed = int(integrated_plate_selector.value)
            _updated = remove_setup_plate(
                integrated_setup_draft,
                _removed,
            )
            set_setup_draft(_updated)
            set_setup_plate(min(_removed, _updated.num_plates))
            set_setup_selection(())
            integrated_plate_resize_message = (
                f"Removed Plate {_removed}; later plates were renumbered."
            )
    except Exception as exc:
        integrated_plate_resize_error = str(exc)
    return integrated_plate_resize_error, integrated_plate_resize_message


@app.cell
def _(
    PLATE_GEOMETRIES,
    PLATE_TYPE_OPTIONS,
    PlateLayoutWidget,
    get_setup_selection,
    integrated_plate_selector,
    integrated_setup_draft,
    mo,
    plate_widget_cells,
):
    if integrated_setup_draft is None:
        _plate_rows = ["A"]
        _plate_columns = [1]
        _plate_cells = [
            {
                "well": "A1",
                "text": "Create a setup draft",
                "summary": "Create a setup draft to begin.",
                "color": None,
            }
        ]
        _selected_wells = []
        _current_plate_type = "Exposure"
    else:
        _plate_rows, _num_columns = PLATE_GEOMETRIES[
            integrated_setup_draft.plate_format
        ]
        _plate_columns = list(range(1, _num_columns + 1))
        _plate_cells = plate_widget_cells(
            integrated_setup_draft,
            int(integrated_plate_selector.value),
        )
        _valid_wells = {cell["well"] for cell in _plate_cells}
        _selected_wells = [
            well for well in get_setup_selection() if well in _valid_wells
        ]
        _current_plate_type = integrated_setup_draft.plate_types[
            int(integrated_plate_selector.value) - 1
        ]
    integrated_plate_grid = mo.ui.anywidget(
        PlateLayoutWidget(
            rows=list(_plate_rows),
            columns=list(_plate_columns),
            cells=list(_plate_cells),
            selected_wells=_selected_wells,
            disabled=integrated_setup_draft is None,
        )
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
    REFERENCE_OPTIONS,
    SELECTION_OPTIONS,
    integrated_plate_grid,
    integrated_plate_selector,
    integrated_setup_draft,
    mo,
    selected_well_targets,
    selected_well_values,
):
    _selected_wells = (
        list(integrated_plate_grid.selected_wells)
        if integrated_setup_draft is not None
        else []
    )
    integrated_selected_targets = (
        selected_well_targets(
            _selected_wells,
            plate=int(integrated_plate_selector.value),
            plate_format=integrated_setup_draft.plate_format,
        )
        if integrated_setup_draft is not None and _selected_wells
        else ()
    )
    _current_values = (
        selected_well_values(
            integrated_setup_draft,
            integrated_selected_targets,
        )
        if integrated_setup_draft is not None and integrated_selected_targets
        else {}
    )
    _disabled = integrated_setup_draft is None

    def _text_value(field):
        value = _current_values.get(field)
        return "" if value is None else str(value)

    def _dropdown_options(options, field):
        current = _text_value(field)
        return list(options) if current in options else [current, *options]

    _replicate_value = _current_values.get("replicate")
    try:
        _replicate_value = max(1, int(_replicate_value))
    except (TypeError, ValueError):
        _replicate_value = 1

    integrated_well_preset = mo.ui.radio(
        options={"Custom values": "custom", "Blank preset": "blank"},
        value="Custom values",
        inline=True,
        label="Well preset",
        disabled=_disabled,
    )
    integrated_condition = mo.ui.text(
        value=_text_value("condition"),
        label="Condition",
        full_width=True,
        disabled=_disabled,
    )
    integrated_reporter = mo.ui.text(
        value=_text_value("reporter"),
        label="Reporter",
        full_width=True,
        disabled=_disabled,
    )
    integrated_selection = mo.ui.dropdown(
        options=_dropdown_options(SELECTION_OPTIONS, "selection"),
        value=_text_value("selection"),
        label="Selection",
        full_width=True,
        disabled=_disabled,
    )
    integrated_parameter_1 = mo.ui.text(
        value=_text_value("parameter_1"),
        label="Parameter 1",
        full_width=True,
        disabled=_disabled,
    )
    integrated_parameter_1_value = mo.ui.text(
        value=_text_value("parameter_1_value"),
        label="Parameter 1 value",
        full_width=True,
        disabled=_disabled,
    )
    integrated_parameter_1_units = mo.ui.text(
        value=_text_value("parameter_1_units"),
        label="Parameter 1 units",
        full_width=True,
        disabled=_disabled,
    )
    integrated_parameter_2 = mo.ui.text(
        value=_text_value("parameter_2"),
        label="Parameter 2",
        full_width=True,
        disabled=_disabled,
    )
    integrated_parameter_2_value = mo.ui.text(
        value=_text_value("parameter_2_value"),
        label="Parameter 2 value",
        full_width=True,
        disabled=_disabled,
    )
    integrated_parameter_2_units = mo.ui.text(
        value=_text_value("parameter_2_units"),
        label="Parameter 2 units",
        full_width=True,
        disabled=_disabled,
    )
    integrated_replicate = mo.ui.number(
        start=1,
        stop=1000,
        step=1,
        value=_replicate_value,
        label="Replicate",
        full_width=True,
        disabled=_disabled,
    )
    integrated_control = mo.ui.dropdown(
        options=_dropdown_options(CONTROL_OPTIONS, "control"),
        value=_text_value("control"),
        label="Control",
        full_width=True,
        disabled=_disabled,
    )
    integrated_reference = mo.ui.dropdown(
        options=_dropdown_options(REFERENCE_OPTIONS, "reference"),
        value=_text_value("reference"),
        label="Reference",
        full_width=True,
        disabled=_disabled,
    )
    integrated_field_inputs = {
        "condition": integrated_condition,
        "reporter": integrated_reporter,
        "selection": integrated_selection,
        "parameter_1": integrated_parameter_1,
        "parameter_1_value": integrated_parameter_1_value,
        "parameter_1_units": integrated_parameter_1_units,
        "parameter_2": integrated_parameter_2,
        "parameter_2_value": integrated_parameter_2_value,
        "parameter_2_units": integrated_parameter_2_units,
        "replicate": integrated_replicate,
        "control": integrated_control,
        "reference": integrated_reference,
    }
    integrated_apply_button = mo.ui.run_button(
        label="Apply to selected wells",
        kind="success",
        full_width=True,
        disabled=_disabled,
    )
    integrated_clear_button = mo.ui.run_button(
        label="Clear selected wells",
        full_width=True,
        disabled=_disabled,
    )
    return (
        integrated_apply_button,
        integrated_clear_button,
        integrated_field_inputs,
        integrated_selected_targets,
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
    LAYOUT_FIELDS,
    integrated_setup_draft,
    mo,
    set_setup_checked_fields,
):
    integrated_check_all_button = mo.ui.button(
        label="Check All",
        on_click=lambda _value: set_setup_checked_fields(
            tuple(LAYOUT_FIELDS)
        ),
        disabled=integrated_setup_draft is None,
        full_width=True,
    )
    return (integrated_check_all_button,)


@app.cell
def _(
    LAYOUT_FIELDS,
    get_setup_checked_fields,
    integrated_setup_draft,
    mo,
    set_setup_checked_fields,
):
    _checked_fields = set(get_setup_checked_fields())

    def _set_field_checked(field, checked):
        updated = set(get_setup_checked_fields())
        if checked:
            updated.add(field)
        else:
            updated.discard(field)
        set_setup_checked_fields(
            tuple(item for item in LAYOUT_FIELDS if item in updated)
        )

    integrated_field_checks = {
        field: mo.ui.checkbox(
            value=field in _checked_fields,
            label="",
            disabled=integrated_setup_draft is None,
            on_change=lambda checked, field=field: _set_field_checked(
                field,
                checked,
            ),
        )
        for field in LAYOUT_FIELDS
    }
    return (integrated_field_checks,)


@app.cell
def _(
    BLANK_PRESET,
    apply_well_values,
    clear_wells,
    integrated_apply_button,
    integrated_clear_button,
    integrated_field_checks,
    integrated_field_inputs,
    integrated_plate_selector,
    integrated_plate_type,
    integrated_plate_type_button,
    integrated_selected_targets,
    integrated_setup_draft,
    integrated_well_preset,
    set_plate_type,
    set_setup_draft,
    set_setup_selection,
):
    integrated_layout_error = None
    integrated_layout_message = None
    if integrated_plate_type_button.value:
        try:
            if integrated_setup_draft is None:
                raise ValueError("Create a setup draft first.")
            _plate = int(integrated_plate_selector.value)
            set_setup_selection(
                tuple(well for _, well in integrated_selected_targets)
            )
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
            _wells = integrated_selected_targets
            if not _wells:
                raise ValueError("Select at least one well.")
            if integrated_clear_button.value:
                _updated = clear_wells(integrated_setup_draft, _wells)
                _verb = "Cleared"
            else:
                if integrated_well_preset.value == "blank":
                    _values = BLANK_PRESET
                else:
                    _checked_fields = [
                        field
                        for field, checkbox in integrated_field_checks.items()
                        if checkbox.value
                    ]
                    if not _checked_fields:
                        raise ValueError(
                            "Check at least one field to apply to the selected wells."
                        )
                    _values = {
                        field: (
                            int(integrated_field_inputs[field].value)
                            if field == "replicate"
                            else integrated_field_inputs[field].value
                        )
                        for field in _checked_fields
                    }
                _updated = apply_well_values(
                    integrated_setup_draft,
                    _wells,
                    _values,
                )
                _verb = "Applied values to"
            set_setup_selection(tuple(well for _, well in _wells))
            set_setup_draft(_updated)
            integrated_layout_message = (
                f"{_verb} {len(_wells)} well(s) on plate {_plate}."
            )
        except Exception as exc:
            integrated_layout_error = str(exc)
    return integrated_layout_error, integrated_layout_message


@app.cell
def _(
    build_layout_clipboard,
    get_setup_keyboard_nonce,
    integrated_plate_grid,
    integrated_plate_selector,
    integrated_setup_clipboard,
    integrated_setup_draft,
    paste_layout_clipboard,
    selected_well_targets,
    set_setup_clipboard,
    set_setup_clipboard_feedback,
    set_setup_draft,
    set_setup_keyboard_nonce,
    set_setup_selection,
):
    _action = dict(integrated_plate_grid.keyboard_action or {})
    _nonce = _action.get("nonce")
    if _nonce and _nonce != get_setup_keyboard_nonce():
        try:
            set_setup_keyboard_nonce(_nonce)
            if integrated_setup_draft is None:
                raise ValueError("Create a setup draft first.")
            _targets = selected_well_targets(
                _action.get("selected_wells", []),
                plate=int(integrated_plate_selector.value),
                plate_format=integrated_setup_draft.plate_format,
            )
            if _action.get("action") == "copy":
                if not _targets:
                    raise ValueError("Select at least one well to copy.")
                _clipboard = build_layout_clipboard(
                    integrated_setup_draft,
                    _targets,
                )
                set_setup_clipboard(_clipboard)
                set_setup_clipboard_feedback(
                    {
                        "kind": "success",
                        "message": (
                            f"Copied {len(_targets)} well(s) with "
                            "Control/Command+C."
                        ),
                    }
                )
            elif _action.get("action") == "paste":
                if integrated_setup_clipboard is None:
                    raise ValueError(
                        "Copy one or more wells before pasting."
                    )
                if not _targets:
                    raise ValueError("Select a paste destination.")
                _updated, _count = paste_layout_clipboard(
                    integrated_setup_draft,
                    _targets,
                    integrated_setup_clipboard,
                )
                set_setup_selection(tuple(well for _, well in _targets))
                set_setup_draft(_updated)
                set_setup_clipboard_feedback(
                    {
                        "kind": "success",
                        "message": (
                            f"Pasted values into {_count} well(s) with "
                            "Control/Command+V."
                        ),
                    }
                )
        except Exception as exc:
            set_setup_clipboard_feedback(
                {"kind": "danger", "message": str(exc)}
            )
    return


@app.cell
def _(get_setup_clipboard):
    integrated_setup_clipboard = get_setup_clipboard()
    return (integrated_setup_clipboard,)


@app.cell
def _(get_setup_clipboard_feedback):
    integrated_clipboard_feedback = get_setup_clipboard_feedback()
    return (integrated_clipboard_feedback,)


@app.cell
def _(integrated_setup_draft, mo):
    _is_edit = (
        integrated_setup_draft is not None
        and integrated_setup_draft.mode == "edit"
    )
    integrated_preview_button = mo.ui.run_button(
        label="Generate plate_setup.xlsx preview",
        kind="success",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    integrated_save_confirm = mo.ui.checkbox(
        label=(
            (
                "I reviewed the current workbook preview and understand that "
                "saving will overwrite this run's setup files."
            )
            if _is_edit
            else (
                "I reviewed the current workbook preview and want to create "
                "this experiment folder."
            )
        ),
        disabled=integrated_setup_draft is None,
    )
    integrated_overwrite_name = mo.ui.text(
        placeholder=(
            integrated_setup_draft.experiment_name if _is_edit else ""
        ),
        label="Type the run name to authorize overwrite",
        full_width=True,
        disabled=not _is_edit,
    )
    integrated_save_button = mo.ui.run_button(
        label=(
            "Overwrite current run setup"
            if _is_edit
            else "Save experiment setup"
        ),
        kind="success",
        full_width=True,
        disabled=integrated_setup_draft is None,
    )
    return (
        integrated_preview_button,
        integrated_overwrite_name,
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
    integrated_edit_config_draft,
    integrated_edit_config_editor,
    integrated_save_button,
    integrated_save_confirm,
    integrated_overwrite_name,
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
            _is_edit = integrated_setup_draft.mode == "edit"
            if _is_edit:
                if (
                    integrated_overwrite_name.value.strip()
                    != integrated_setup_draft.experiment_name
                ):
                    raise ValueError(
                        "Type the exact run name to authorize the overwrite."
                    )
                if integrated_edit_config_draft is None:
                    raise ValueError("Resolve the master_config.yaml syntax first.")
                if not integrated_edit_config_draft.valid:
                    raise ValueError(
                        "Resolve the master_config.yaml validation errors "
                        "before overwriting the run."
                    )
            with mo.status.spinner(
                title=f"Saving {integrated_setup_draft.experiment_name}",
                subtitle=(
                    "Replacing setup files while preserving run data and outputs."
                    if _is_edit
                    else "Writing the run folder and starter files atomically."
                ),
            ):
                integrated_save_result = save_integrated_setup(
                    integrated_setup_draft,
                    master_config_text=(
                        integrated_edit_config_editor.value
                        if _is_edit
                        else None
                    ),
                    overwrite_existing=_is_edit,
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
    drive_source_files,
    enqueue_pipeline_job,
    notify_long_jobs,
    primary_source,
    process_button,
    process_confirm,
    pipeline_plan,
    secondary_source,
    selected_run,
):
    pipeline_job = None
    pipeline_error = None
    queued_sources = ()
    if process_button.value:
        try:
            if selected_run is None:
                raise ValueError("Select an experiment before processing.")
            if not process_confirm.value:
                raise ValueError("Confirm the run and source selection first.")
            if pipeline_plan is None or not pipeline_plan.ready:
                raise ValueError(
                    pipeline_plan.reason
                    if pipeline_plan is not None
                    else "Build a valid pipeline execution plan first."
                )

            _runs_import = "data_import" in pipeline_plan.stages
            primary_path = None
            secondary_path = None
            selected_drive_sources = []
            if _runs_import:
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
                if primary_path in drive_paths:
                    selected_drive_sources.append(primary_path)
                if secondary_path in drive_paths:
                    selected_drive_sources.append(secondary_path)

                if selected_run.requires_two_sources and secondary_path is None:
                    raise ValueError(
                        f"{selected_run.import_module} needs both source roles."
                    )
                if selected_drive_sources and len(
                    selected_drive_sources
                ) not in {1, 2}:
                    raise ValueError("Select one or two Drive source workbooks.")
                if selected_drive_sources and (
                    primary_path not in drive_paths
                    or (
                        secondary_path is not None
                        and secondary_path not in drive_paths
                    )
                ):
                    raise ValueError(
                        "Use either Drive sources or existing raw-data files, "
                        "not both."
                    )

                queued_sources = tuple(
                    path
                    for path in (primary_path, secondary_path)
                    if path is not None
                )
            pipeline_job = enqueue_pipeline_job(
                selected_run,
                stages=pipeline_plan.stages,
                source_files=queued_sources,
                copy_sources=bool(selected_drive_sources),
                notify_when_complete=notify_long_jobs.value,
            )
        except Exception as exc:
            pipeline_error = str(exc)
    return pipeline_error, pipeline_job, queued_sources


@app.cell
def _(mo):
    job_refresh = mo.ui.refresh(
        options=["2s", "5s", "15s"],
        default_interval="2s",
        label="Refresh job queue",
    )
    job_search = mo.ui.text(
        placeholder="Run, attempt, stage, error, or console text",
        label="Search attempts and logs",
        full_width=True,
        debounce=400,
    )
    job_status_filter = mo.ui.dropdown(
        options={
            "All statuses": "all",
            "Queued": "queued",
            "Starting": "starting",
            "Running": "running",
            "Cancelling": "cancelling",
            "Succeeded": "succeeded",
            "Failed": "failed",
            "Canceled": "canceled",
        },
        value="All statuses",
        allow_select_none=False,
        label="Job status",
        full_width=True,
    )
    return job_refresh, job_search, job_status_filter


@app.cell
def _(
    job_refresh,
    job_search,
    job_status_filter,
    list_pipeline_jobs,
):
    _job_refresh_tick = job_refresh.value
    pipeline_jobs = list_pipeline_jobs(
        query=job_search.value,
        status=job_status_filter.value,
    )
    pipeline_job_rows = [job.table_row() for job in pipeline_jobs]
    return pipeline_job_rows, pipeline_jobs


@app.cell
def _(
    embedded_report_revision,
    get_embedded_report,
    html_lib,
    job_refresh,
    mo,
    prepare_embedded_report,
    re,
    selected_run,
    set_embedded_report,
    workflow_tabs,
):
    _embedded_refresh_tick = job_refresh.value
    _embedded_report_state = get_embedded_report()
    if (
        workflow_tabs.value == "3 · Browse results"
        and selected_run is not None
    ):
        _revision = embedded_report_revision(selected_run)
        if _revision is not None and _embedded_report_state[0] != _revision:
            try:
                _embedded_assets = []

                def _asset_url(path):
                    _image = mo.image(path)
                    _embedded_assets.append(_image)
                    _image_html = _image.text
                    _match = re.search(
                        r"\bsrc=(['\"])(.*?)\1",
                        _image_html,
                    )
                    if _match is None:
                        raise ValueError(
                            f"Could not virtualize report image: {path}"
                        )
                    return html_lib.unescape(_match.group(2))

                _embedded_html = prepare_embedded_report(
                    selected_run,
                    _asset_url,
                )
                set_embedded_report(
                    (
                        _revision,
                        _embedded_html,
                        None,
                        tuple(_embedded_assets),
                    )
                )
            except Exception as exc:
                set_embedded_report((_revision, "", str(exc), ()))
        elif _revision is None and _embedded_report_state[0] is not None:
            set_embedded_report((None, "", None, ()))
    return


@app.cell
def _(get_embedded_report, mo):
    embedded_report_state = get_embedded_report()
    embedded_report_error = embedded_report_state[2]
    embedded_run_hub = (
        mo.iframe(
            embedded_report_state[1],
            width="100%",
            height="1200px",
        )
        if embedded_report_state[1]
        else mo.callout(
            "This run has no experiment_hub.html yet. Queue Reporting or "
            "regenerate the report to display it here.",
            kind="info",
        )
    )
    return embedded_report_error, embedded_report_state, embedded_run_hub


@app.cell
def _(
    embedded_report_revision,
    get_plot_versions_state,
    job_refresh,
    list_plot_versions,
    selected_run,
    set_plot_versions_state,
):
    _plot_version_refresh_tick = job_refresh.value
    _current_version_state = get_plot_versions_state()
    _version_root = (
        selected_run.path / "results" / ".plot_versions"
        if selected_run is not None
        else None
    )
    _version_directories = (
        tuple(
            sorted(
                (
                    path.parent.name,
                    path.stat().st_mtime_ns,
                    path.stat().st_size,
                )
                for path in _version_root.glob("*/metadata.json")
                if path.is_file()
            )
        )
        if _version_root is not None and _version_root.is_dir()
        else ()
    )
    _run_name = selected_run.name if selected_run is not None else None
    _version_signature = (
        embedded_report_revision(selected_run)
        if selected_run is not None
        else None,
        _version_directories,
    )
    if (
        _current_version_state[0] != _run_name
        or _current_version_state[1] != _version_signature
    ):
        _versions = (
            list_plot_versions(selected_run)
            if selected_run is not None
            else ()
        )
        set_plot_versions_state(
            (_run_name, _version_signature, _versions)
        )
    return


@app.cell
def _(get_plot_versions_state):
    _plot_version_state = get_plot_versions_state()
    plot_versions = _plot_version_state[2]
    plot_version_rows = [version.table_row() for version in plot_versions]
    return plot_version_rows, plot_versions


@app.cell
def _(mo, plot_versions):
    _version_options = {
        (
            f"{version.created_at} · {version.reason} · "
            f"{len(version.plots)} plots"
        ): version.id
        for version in plot_versions
    }
    plot_version_selector = mo.ui.dropdown(
        options=_version_options,
        value=next(iter(_version_options), None),
        allow_select_none=True,
        searchable=True,
        label="Previous graph version",
        full_width=True,
        disabled=not _version_options,
    )
    return (plot_version_selector,)


@app.cell
def _(plot_version_selector, plot_versions):
    _selected_version_id = plot_version_selector.value
    selected_plot_version = next(
        (
            version
            for version in plot_versions
            if version.id == _selected_version_id
        ),
        None,
    )
    return (selected_plot_version,)


@app.cell
def _(compare_plot_version, selected_plot_version, selected_run):
    plot_comparisons = (
        compare_plot_version(selected_run, selected_plot_version.id)
        if selected_run is not None and selected_plot_version is not None
        else ()
    )
    return (plot_comparisons,)


@app.cell
def _(mo, plot_comparisons):
    _comparison_options = {
        comparison.label: comparison.key
        for comparison in plot_comparisons
    }
    comparison_plot_selector = mo.ui.dropdown(
        options=_comparison_options,
        value=next(iter(_comparison_options), None),
        allow_select_none=True,
        searchable=True,
        label="Graph to compare",
        full_width=True,
        disabled=not _comparison_options,
    )
    return (comparison_plot_selector,)


@app.cell
def _(comparison_plot_selector, plot_comparisons):
    _selected_plot_key = comparison_plot_selector.value
    selected_plot_comparison = next(
        (
            comparison
            for comparison in plot_comparisons
            if comparison.key == _selected_plot_key
        ),
        None,
    )
    return (selected_plot_comparison,)


@app.cell
def _(mo, selected_plot_comparison):
    if selected_plot_comparison is None:
        plot_comparison_view = mo.callout(
            "Choose a saved version to compare its graphs with the current set.",
            kind="info",
        )
    else:
        _current_plot = (
            mo.image(
                selected_plot_comparison.current_path,
                width="100%",
                alt=f"Current {selected_plot_comparison.title}",
            )
            if selected_plot_comparison.current_path is not None
            else mo.callout("This graph is not present in the current set.", kind="warn")
        )
        _previous_plot = (
            mo.image(
                selected_plot_comparison.previous_path,
                width="100%",
                alt=f"Previous {selected_plot_comparison.title}",
            )
            if selected_plot_comparison.previous_path is not None
            else mo.callout("This graph was not present in the saved version.", kind="warn")
        )
        plot_comparison_view = mo.vstack(
            [
                mo.callout(
                    (
                        f"**{selected_plot_comparison.title}** · "
                        f"{selected_plot_comparison.status}"
                    ),
                    kind=(
                        "info"
                        if selected_plot_comparison.status == "Unchanged"
                        else "warn"
                    ),
                ),
                mo.hstack(
                    [
                        mo.vstack([mo.md("#### Current"), _current_plot]),
                        mo.vstack([mo.md("#### Previous"), _previous_plot]),
                    ],
                    widths="equal",
                    align="start",
                    wrap=True,
                    gap=1,
                ),
            ],
            gap=0.75,
        )
    return (plot_comparison_view,)


@app.cell
def _(mo):
    restore_plot_version_confirm = mo.ui.checkbox(
        label=(
            "Restore this version's master configuration and complete graph "
            "set. The current state will be snapshotted first."
        )
    )
    return (restore_plot_version_confirm,)


@app.cell
def _(
    mo,
    restore_plot_version_confirm,
    selected_plot_version,
    selected_run,
):
    queue_plot_restore_button = mo.ui.run_button(
        label="Queue version restore",
        kind="danger",
        full_width=True,
        disabled=(
            selected_run is None
            or selected_plot_version is None
            or not restore_plot_version_confirm.value
        ),
    )
    return (queue_plot_restore_button,)


@app.cell
def _(
    enqueue_pipeline_job,
    notify_long_jobs,
    queue_plot_restore_button,
    selected_plot_version,
    selected_run,
):
    plot_restore_error = None
    plot_restore_job = None
    if queue_plot_restore_button.value:
        try:
            if selected_run is None or selected_plot_version is None:
                raise ValueError("Select a run and previous graph version.")
            plot_restore_job = enqueue_pipeline_job(
                selected_run,
                stages=("reporting",),
                restore_version_id=selected_plot_version.id,
                notify_when_complete=notify_long_jobs.value,
            )
        except Exception as exc:
            plot_restore_error = str(exc)
    return plot_restore_error, plot_restore_job


@app.cell
def _(
    get_selected_job_id,
    mo,
    pipeline_jobs,
    set_selected_job_id,
):
    _job_options = {
        (
            f"{job.queued_at} · {job.run_name} · "
            f"{job.status.capitalize()} · {job.id}"
        ): job.id
        for job in pipeline_jobs
    }
    _requested_job_id = get_selected_job_id()
    _selected_job_id = (
        _requested_job_id
        if _requested_job_id in _job_options.values()
        else next(iter(_job_options.values()), None)
    )
    _selected_job_label = next(
        (
            label
            for label, value in _job_options.items()
            if value == _selected_job_id
        ),
        next(iter(_job_options), None),
    )
    selected_job_selector = mo.ui.dropdown(
        options=_job_options,
        value=_selected_job_label,
        allow_select_none=True,
        searchable=True,
        label="Selected attempt",
        full_width=True,
        disabled=not _job_options,
        on_change=set_selected_job_id,
    )
    selected_pipeline_job = next(
        (
            job
            for job in pipeline_jobs
            if job.id == _selected_job_id
        ),
        None,
    )
    cancel_job_button = mo.ui.run_button(
        label="Cancel selected job",
        kind="danger",
        full_width=True,
        disabled=(
            selected_pipeline_job is None
            or selected_pipeline_job.status
            not in {"queued", "starting", "running", "cancelling"}
        ),
    )
    return (
        cancel_job_button,
        selected_job_selector,
        selected_pipeline_job,
    )


@app.cell
def _(
    cancel_job_button,
    cancel_pipeline_job,
    selected_pipeline_job,
):
    cancel_job_error = None
    cancel_job_result = None
    if cancel_job_button.value:
        try:
            if selected_pipeline_job is None:
                raise ValueError("Select an active job first.")
            cancel_job_result = cancel_pipeline_job(
                selected_pipeline_job.id
            )
        except Exception as exc:
            cancel_job_error = str(exc)
    return cancel_job_error, cancel_job_result


@app.cell
def _(read_pipeline_job_log, selected_pipeline_job):
    selected_job_log = (
        read_pipeline_job_log(selected_pipeline_job.id)
        if selected_pipeline_job is not None
        else ""
    )
    return (selected_job_log,)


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
    integrated_add_plate_button,
    integrated_apply_button,
    integrated_check_all_button,
    integrated_clear_button,
    integrated_clone_source,
    integrated_clipboard_feedback,
    integrated_default_plate_type,
    integrated_edit_config_draft,
    integrated_edit_config_editor,
    integrated_edit_config_error,
    integrated_edit_source,
    integrated_field_checks,
    integrated_field_inputs,
    integrated_initialize_button,
    integrated_initialize_error,
    integrated_initialize_message,
    integrated_layout_error,
    integrated_layout_message,
    integrated_new_plate_type,
    integrated_overwrite_name,
    integrated_plate_count,
    integrated_plate_format,
    integrated_plate_grid,
    integrated_plate_resize_error,
    integrated_plate_resize_message,
    integrated_plate_selector,
    integrated_plate_type,
    integrated_plate_type_button,
    integrated_preview_button,
    integrated_preview_error,
    integrated_proposal_error,
    integrated_remove_plate_button,
    integrated_save_button,
    integrated_save_confirm,
    integrated_save_error,
    integrated_save_result,
    integrated_selected_targets,
    integrated_setup_clipboard,
    integrated_setup_date,
    integrated_setup_draft,
    integrated_setup_family,
    integrated_setup_mode,
    integrated_setup_proposal,
    integrated_well_preset,
    integrated_workbook_preview,
    mo,
):
    if integrated_setup_mode.value == "edit":
        _proposal_notice = mo.callout(
            (
                "This mode edits the selected run in place. Raw data, results, "
                "plots, reports, and analysis artifacts are preserved."
            ),
            kind="warn",
        )
    elif integrated_proposal_error:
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

    if integrated_setup_mode.value == "clone":
        _source_control = integrated_clone_source
    elif integrated_setup_mode.value == "edit":
        _source_control = integrated_edit_source
    else:
        _source_control = mo.md("")
    _run_identity_controls = (
        mo.hstack(
            [integrated_setup_date, integrated_setup_family],
            widths="equal",
            align="end",
            wrap=True,
            gap=1,
        )
        if integrated_setup_mode.value != "edit"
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
        else (
            mo.callout(
                "Plate format, plate types, well assignments, and configuration "
                "will be loaded from the selected run and edited in place.",
                kind="warn",
            )
            if integrated_setup_mode.value == "edit"
            else mo.callout(
                "Plate format, plate types, and well assignments will be copied "
                "from the selected run and can be edited before saving.",
                kind="info",
            )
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
                        {
                            "clone": "Cloned layout",
                            "edit": "Editing in place",
                        }.get(integrated_setup_draft.mode, "New layout")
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

    if integrated_plate_resize_error:
        _plate_resize_notice = mo.callout(
            integrated_plate_resize_error,
            kind="danger",
        )
    elif integrated_plate_resize_message:
        _plate_resize_notice = mo.callout(
            integrated_plate_resize_message,
            kind="success",
        )
    else:
        _plate_resize_notice = mo.md("")

    if integrated_clipboard_feedback is not None:
        _clipboard_notice = mo.callout(
            integrated_clipboard_feedback["message"],
            kind=integrated_clipboard_feedback["kind"],
        )
    elif integrated_setup_clipboard is not None:
        _clipboard_count = (
            len(integrated_setup_clipboard["cells"])
            if integrated_setup_clipboard["mode"] == "block"
            else 1
        )
        _clipboard_notice = mo.callout(
            (
                f"Clipboard ready: **{integrated_setup_clipboard['mode']}** "
                f"copy with {_clipboard_count} well(s)."
            ),
            kind="info",
        )
    else:
        _clipboard_notice = mo.md("")

    _selected_well_label = (
        ", ".join(well for _, well in integrated_selected_targets)
        if integrated_selected_targets
        else "None"
    )

    def _field_control(field):
        return mo.hstack(
            [
                integrated_field_checks[field],
                integrated_field_inputs[field],
            ],
            widths=[0, 1],
            align="end",
            gap=0.25,
        )

    _plate_surface = mo.vstack(
        [
            integrated_plate_grid,
            mo.callout(
                f"Selected wells: **{_selected_well_label}**",
                kind="info",
            ),
        ],
        gap=0.75,
    ).style(
        {
            "min-width": "0",
            "max-width": "100%",
            "overflow": "hidden",
        }
    )

    _field_editor = mo.vstack(
        [
            integrated_well_preset,
            integrated_check_all_button,
            _field_control("condition"),
            _field_control("reporter"),
            _field_control("selection"),
            _field_control("replicate"),
            _field_control("parameter_1"),
            _field_control("parameter_1_value"),
            _field_control("parameter_1_units"),
            _field_control("parameter_2"),
            _field_control("parameter_2_value"),
            _field_control("parameter_2_units"),
            _field_control("control"),
            _field_control("reference"),
            mo.vstack(
                [integrated_apply_button, integrated_clear_button],
                gap=0.75,
            ),
            _layout_notice,
            _clipboard_notice,
        ],
        gap=0.5,
    ).style(
        {
            "min-width": "0",
            "max-width": "100%",
            "width": "100%",
        }
    )

    _plate_and_fields = mo.Html(
        (
            '<div style="display:grid;'
            'grid-template-columns:minmax(0,1fr) '
            'clamp(18rem,34vw,24rem);'
            'gap:1rem;max-width:100%;width:100%;min-width:0;">'
            '<div style="min-width:0;max-width:100%;overflow:hidden;">'
            f"{_plate_surface.text}"
            "</div>"
            '<div style="min-width:0;max-width:100%;overflow:hidden;">'
            f"{_field_editor.text}"
            "</div>"
            "</div>"
        )
    )

    _layout_editor = mo.vstack(
        [
            mo.md(
                "### Plate layout\n"
                "Click a well or drag across a rectangle to select multiple "
                "wells. Hold Control or Command to add another region. Use "
                "**Control/Command+C** and **Control/Command+V** while a plate "
                "well is focused to copy and paste. A single selected well "
                "loads its saved values in the editor on the right."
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
            mo.hstack(
                [
                    integrated_new_plate_type,
                    integrated_add_plate_button,
                    integrated_remove_plate_button,
                ],
                widths=[1, 1, 1],
                align="end",
                wrap=True,
                gap=1,
            ),
            mo.callout(
                "Adding creates a blank trailing plate. Removing deletes only "
                "the selected plate from the draft, including its unsaved "
                "layout, and renumbers later plates.",
                kind="info",
            ),
            _plate_resize_notice,
            _plate_and_fields,
        ],
        gap=1,
    )

    if integrated_setup_draft is None or integrated_setup_draft.mode != "edit":
        _edit_config_section = mo.md("")
    else:
        if integrated_edit_config_error:
            _config_notice = mo.callout(
                integrated_edit_config_error,
                kind="danger",
            )
        elif integrated_edit_config_draft is None:
            _config_notice = mo.callout(
                "Load the run's configuration to edit it.",
                kind="warn",
            )
        elif integrated_edit_config_draft.valid:
            _config_notice = mo.callout(
                "The edited configuration is valid for this run.",
                kind="success",
            )
        else:
            _config_notice = mo.vstack(
                [
                    mo.callout(
                        "Resolve these configuration issues before saving.",
                        kind="danger",
                    ),
                    mo.ui.table(
                        [
                            {
                                "Path": issue.path,
                                "Message": issue.message,
                            }
                            for issue in integrated_edit_config_draft.issues
                        ],
                        selection=None,
                        pagination=False,
                        show_download=False,
                        show_search=False,
                    ),
                ],
                gap=0.75,
            )
        _edit_config_section = mo.vstack(
            [
                mo.md(
                    "### Run configuration\n"
                    "This is the run's current `master_config.yaml`. It is "
                    "validated before the in-place save is allowed."
                ),
                integrated_edit_config_editor,
                _config_notice,
            ],
            gap=0.75,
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
        def _sheet_cell_style(sheet):
            def _style(row_id, column_name, _value):
                try:
                    color = sheet.fills[int(row_id)].get(column_name)
                except (IndexError, KeyError, TypeError, ValueError):
                    color = None
                return (
                    {"backgroundColor": color, "color": "#111827"}
                    if color
                    else {}
                )

            return _style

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
                style_cell=_sheet_cell_style(sheet),
                label=f"{sheet.name} worksheet preview",
            )
            for sheet in integrated_workbook_preview.sheets
        }
        _preview_content = mo.vstack(
            [
                mo.callout(
                    (
                        "Preview generated from the current draft as "
                        f"`{integrated_workbook_preview.workbook_path.name}`. "
                        "The table colors are read directly from the generated "
                        "workbook's Selection fills."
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
        if integrated_save_result.overwritten:
            _save_notice = mo.callout(
                (
                    f"Updated `{integrated_save_result.run_path.name}` in place. "
                    "Raw data and existing outputs were preserved. The previous "
                    "setup files are available in "
                    f"`{integrated_save_result.backup_path.relative_to(integrated_save_result.run_path)}`."
                ),
                kind="success",
            )
        else:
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
                "Start a family from scratch, inherit a previous layout, or "
                "edit a current run in place. New replicates are selected "
                "across all matching runs, regardless of run date."
            ),
            integrated_setup_mode,
            _run_identity_controls,
            _source_control,
            _new_plate_controls,
            _proposal_notice,
            integrated_initialize_button,
            _initialize_notice,
            _draft_summary,
            _layout_editor,
            _edit_config_section,
            mo.md("### Workbook preview"),
            integrated_preview_button,
            _preview_content,
            integrated_save_confirm,
            (
                integrated_overwrite_name
                if (
                    integrated_setup_draft is not None
                    and integrated_setup_draft.mode == "edit"
                )
                else mo.md("")
            ),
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
    comparison_plot_selector,
    drive_source_files,
    embedded_report_error,
    embedded_run_hub,
    integrated_setup_panel,
    job_refresh,
    job_search,
    job_status_filter,
    mo,
    notify_long_jobs,
    open_error,
    open_folder_button,
    open_hub_button,
    open_message,
    pipeline_error,
    pipeline_execution_mode,
    pipeline_job,
    pipeline_job_rows,
    pipeline_plan,
    pipeline_stage_selector,
    plot_comparison_view,
    plot_config_draft,
    plot_config_draft_error,
    plot_params_editor,
    plot_params_error,
    plot_rerun_confirm,
    plot_rerun_error,
    plot_rerun_job,
    plot_rerun_plan,
    plot_restore_error,
    plot_restore_job,
    plot_version_rows,
    plot_version_selector,
    primary_source,
    process_button,
    process_confirm,
    queued_sources,
    queue_plot_rerun_button,
    queue_plot_restore_button,
    refresh_runs,
    regenerate_button,
    render_command_feedback,
    report_error,
    report_result,
    reload_plot_params_button,
    restore_plot_version_confirm,
    results_tabs,
    run_rows,
    run_selector,
    secondary_source,
    selected_job_log,
    selected_job_selector,
    selected_pipeline_job,
    selected_plot_version,
    selected_run,
    setup_button,
    setup_error,
    setup_launch,
    setup_name,
    setup_plate_format,
    svg_download_button,
    svg_download_error,
    svg_plot_selector,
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
    queued_source_note = (
        mo.callout(
            "Sources scheduled: "
            + ", ".join(path.name for path in queued_sources),
            kind="info",
        )
        if queued_sources
        else mo.md("")
    )
    if pipeline_error:
        pipeline_queue_feedback = mo.callout(
            pipeline_error,
            kind="danger",
        )
    elif pipeline_job is not None:
        pipeline_queue_feedback = mo.callout(
            (
                f"Queued `{pipeline_job.id}` for `{pipeline_job.run_name}`. "
                "The scheduler will start it when a worker is available."
            ),
            kind="success",
        )
    else:
        pipeline_queue_feedback = mo.md("")
    if pipeline_plan is None:
        pipeline_plan_notice = mo.callout(
            "Select an experiment to inspect stage readiness.",
            kind="warn",
        )
        pipeline_status_table = mo.md("")
        pipeline_plan_text = "No execution plan is available."
        _plan_runs_import = False
    else:
        pipeline_status_table = mo.ui.table(
            [status.table_row() for status in pipeline_plan.statuses],
            selection=None,
            pagination=False,
            show_column_summaries=False,
            show_data_types=False,
            show_download=False,
            show_search=False,
            label="Pipeline stage readiness",
        )
        pipeline_plan_text = (
            " → ".join(
                status.label
                for status in pipeline_plan.statuses
                if status.name in pipeline_plan.stages
            )
            or "No stages"
        )
        pipeline_plan_notice = mo.callout(
            (
                f"Execution plan: **{pipeline_plan_text}**. "
                f"{pipeline_plan.reason}"
            ),
            kind="success" if pipeline_plan.ready else "danger",
        )
        _plan_runs_import = "data_import" in pipeline_plan.stages
    _source_controls = (
        mo.vstack(
            [
                mo.callout(source_note, kind="info"),
                mo.hstack(
                    [primary_source, secondary_source],
                    widths="equal",
                    align="end",
                    wrap=True,
                    gap=1,
                ),
            ],
            gap=0.75,
        )
        if _plan_runs_import
        else mo.callout(
            "This plan reuses persisted upstream artifacts; raw source "
            "selection and copying are skipped.",
            kind="info",
        )
    )
    pipeline_jobs_table = (
        mo.ui.table(
            pipeline_job_rows,
            selection=None,
            pagination=True,
            page_size=12,
            show_column_summaries=False,
            show_data_types=False,
            show_download=False,
            show_search=False,
            label="Pipeline job attempts",
        )
        if pipeline_job_rows
        else mo.callout(
            "No queued or historical attempts match the current filters.",
            kind="info",
        )
    )
    if cancel_job_error:
        cancel_job_feedback = mo.callout(cancel_job_error, kind="danger")
    elif cancel_job_result is not None:
        cancel_job_feedback = mo.callout(
            (
                f"Cancellation requested for `{cancel_job_result.id}`. "
                f"Current status: **{cancel_job_result.status}**."
            ),
            kind="warn",
        )
    else:
        cancel_job_feedback = mo.md("")
    if selected_pipeline_job is None:
        selected_job_details = mo.md("")
    else:
        _current_stage = (
            next(
                (
                    status.label
                    for status in pipeline_plan.statuses
                    if status.name == selected_pipeline_job.current_stage
                ),
                selected_pipeline_job.current_stage,
            )
            if (
                pipeline_plan is not None
                and selected_pipeline_job.current_stage is not None
            )
            else (selected_pipeline_job.current_stage or "—")
        )
        selected_job_details = mo.vstack(
            [
                mo.hstack(
                    [
                        mo.stat(
                            selected_pipeline_job.status.capitalize(),
                            label="Attempt status",
                        ),
                        mo.stat(
                            f"{selected_pipeline_job.progress_percent}%",
                            label="Stage progress",
                        ),
                        mo.stat(
                            _current_stage,
                            label="Current stage",
                        ),
                    ],
                    widths="equal",
                    wrap=True,
                    gap=1,
                ),
                mo.accordion(
                    {
                        f"Attempt log · {selected_pipeline_job.id}": (
                            mo.plain_text(
                                selected_job_log
                                or "(Log has not been created yet.)"
                            )
                        )
                    },
                    lazy=False,
                ),
            ],
            gap=0.75,
        )
    job_management_panel = mo.vstack(
        [
            mo.md(
                "### Background jobs\n"
                "Up to two different runs execute concurrently. Additional "
                "attempts remain queued, and attempts for the same run execute "
                "one at a time. The queue and logs survive hub restarts."
            ),
            mo.hstack(
                [job_search, job_status_filter, job_refresh],
                widths=[2, 1, 1],
                align="end",
                wrap=True,
                gap=1,
            ),
            pipeline_jobs_table,
            selected_job_selector,
            selected_job_details,
            cancel_job_button,
            cancel_job_feedback,
        ],
        gap=0.75,
    )
    process_panel = mo.vstack(
        [
            mo.md(
                "### Process an existing run\n"
                "Choose one stage, its required downstream reruns, or the "
                "automatically recommended plan. Import and Transform persist "
                "reusable runtime caches, so plotting-only changes keep successful "
                "upstream results."
            ),
            mo.hstack(
                [pipeline_execution_mode, pipeline_stage_selector],
                widths="equal",
                align="end",
                wrap=True,
                gap=1,
            ),
            pipeline_plan_notice,
            pipeline_status_table,
            _source_controls,
            notify_long_jobs,
            process_confirm,
            process_button,
            queued_source_note,
            pipeline_queue_feedback,
            mo.md("---"),
            job_management_panel,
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

    if embedded_report_error:
        embedded_report_notice = mo.callout(
            embedded_report_error,
            kind="danger",
        )
    else:
        embedded_report_notice = mo.md("")
    svg_download_notice = (
        mo.callout(svg_download_error, kind="danger")
        if svg_download_error
        else mo.md(
            "Choose an existing SVG or one indexed PDF page. Existing SVGs "
            "download immediately; indexed pages render only that graph, save "
            "it in the run's `results/svg/` plot folder, and download the same "
            "file."
        )
    )
    embedded_report_panel = mo.vstack(
        [
            mo.md(
                "### Current run hub\n"
                "The run-local report is displayed here with its existing plot "
                "filters, tables, and navigation. It refreshes automatically after "
                "a queued Reporting stage succeeds."
            ),
            embedded_report_notice,
            mo.hstack(
                [svg_plot_selector, svg_download_button],
                widths=[3, 1],
                align="end",
                wrap=True,
                gap=1,
            ),
            svg_download_notice,
            embedded_run_hub,
        ],
        gap=1,
    )

    if plot_params_error:
        plot_draft_notice = mo.callout(plot_params_error, kind="danger")
    elif plot_config_draft_error:
        plot_draft_notice = mo.callout(
            plot_config_draft_error,
            kind="danger",
        )
    elif plot_config_draft is None:
        plot_draft_notice = mo.callout(
            "Select a configured run to edit its plotting parameters.",
            kind="info",
        )
    elif not plot_config_draft.valid:
        _plot_issue_text = "\n".join(
            f"- `{issue.path}`: {issue.message}"
            for issue in plot_config_draft.issues
            if issue.severity == "error"
        )
        plot_draft_notice = mo.callout(
            "Resolve these configuration errors before queuing:\n"
            + _plot_issue_text,
            kind="danger",
        )
    elif plot_rerun_plan is None or not plot_rerun_plan.ready:
        plot_draft_notice = mo.callout(
            (
                plot_rerun_plan.reason
                if plot_rerun_plan is not None
                else "Plotting prerequisites are unavailable."
            ),
            kind="danger",
        )
    elif not plot_config_draft.changed:
        plot_draft_notice = mo.callout(
            "The plotting draft matches the current master configuration.",
            kind="info",
        )
    else:
        plot_draft_notice = mo.callout(
            "The draft changes only `plotting.params`; Import and Transform "
            "will be reused while all graphs and the report are regenerated.",
            kind="success",
        )

    plot_config_diff = (
        mo.accordion(
            {
                "Review master_config.yaml difference": mo.plain_text(
                    plot_config_draft.diff_text
                )
            },
            lazy=False,
        )
        if plot_config_draft is not None and plot_config_draft.changed
        else mo.md("")
    )
    if plot_rerun_error:
        plot_rerun_feedback = mo.callout(plot_rerun_error, kind="danger")
    elif plot_rerun_job is not None:
        plot_rerun_feedback = mo.callout(
            (
                f"Queued plotting attempt `{plot_rerun_job.id}`. Its worker will "
                "snapshot the current configuration and graph set before applying "
                "this draft."
            ),
            kind="success",
        )
    else:
        plot_rerun_feedback = mo.md("")
    plot_rerun_panel = mo.vstack(
        [
            mo.md(
                "### Modify and rerun all graphs\n"
                "Edit the selected run's plotting parameters. The background "
                "worker reruns Plotting → Reporting and rolls back automatically "
                "if the attempt fails or is canceled."
            ),
            reload_plot_params_button,
            plot_params_editor,
            plot_draft_notice,
            plot_config_diff,
            notify_long_jobs,
            plot_rerun_confirm,
            queue_plot_rerun_button,
            plot_rerun_feedback,
        ],
        gap=1,
    )

    plot_versions_table = (
        mo.ui.table(
            plot_version_rows,
            selection=None,
            pagination=True,
            page_size=8,
            show_column_summaries=False,
            show_data_types=False,
            show_download=False,
            show_search=False,
            label="Saved graph versions",
        )
        if plot_version_rows
        else mo.callout(
            "No previous graph versions exist yet. The first interactive rerun "
            "will snapshot the current graph set.",
            kind="info",
        )
    )
    if plot_restore_error:
        plot_restore_feedback = mo.callout(plot_restore_error, kind="danger")
    elif plot_restore_job is not None:
        plot_restore_feedback = mo.callout(
            (
                f"Queued restore attempt `{plot_restore_job.id}` for "
                f"`{selected_plot_version.id}`. The current state will be "
                "snapshotted before restoration."
            ),
            kind="success",
        )
    else:
        plot_restore_feedback = mo.md("")
    plot_compare_panel = mo.vstack(
        [
            mo.md(
                "### Compare and restore graph versions\n"
                "Choose a saved version, then inspect matching SVG graphs side by "
                "side. Matching ignores the numeric page prefix used in filenames."
            ),
            plot_versions_table,
            plot_version_selector,
            comparison_plot_selector,
            plot_comparison_view,
            mo.md("### Restore the selected version"),
            restore_plot_version_confirm,
            queue_plot_restore_button,
            plot_restore_feedback,
        ],
        gap=1,
    )

    results_panels = {
        "Run hub": embedded_report_panel,
        "Rerun graphs": plot_rerun_panel,
        "Compare & restore": plot_compare_panel,
        "Runs": run_table,
    }
    active_results_panel = results_panels.get(
        results_tabs.value,
        embedded_report_panel,
    )
    browse_panel = mo.vstack(
        [
            mo.md(
                "### Browse completed runs\n"
                "View the run hub internally, rerun plots, compare versions, or "
                "restore an earlier configuration and graph set."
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
            results_tabs,
            active_results_panel,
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
