#!/usr/bin/env python3
"""Local Marimo control surface for experiment setup, processing, and browsing."""

import marimo

__generated_with = "0.23.14"
app = marimo.App(width="full")


@app.cell
def _():
    import base64
    from datetime import datetime
    from pathlib import Path

    import marimo as mo

    from functions.pipeline_stages import STAGE_LABELS
    from functions.main_hub import (
        pipeline_submission,
        setup_actions,
        setup_session,
    )
    from functions.main_hub.config_builder import (
        build_master_config_preview,
        discover_config_modules,
        module_catalog_by_key,
        parse_master_config_draft,
        write_master_config,
    )
    from functions.main_hub.condition_planning import (
        condition_plan_csv,
        condition_plan_markdown,
        condition_plan_table_markdown,
        empty_condition_plan,
    )
    from functions.main_hub.integrated_setup import (
        CONTROL_OPTIONS,
        LAYOUT_FIELDS,
        PLATE_TYPE_OPTIONS,
        REFERENCE_OPTIONS,
        SELECTION_OPTIONS,
        build_plate_setup_preview,
        prepare_well_editor_selection,
        propose_setup,
        save_integrated_setup,
    )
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
        plot_versions_revision,
        plotting_params_yaml,
        prepare_embedded_report,
    )
    from functions.main_hub.run_hub_widget import RunHubWidget
    from functions.main_hub.views import config as config_view
    from functions.main_hub.views import embedded_report as embedded_report_view
    from functions.main_hub.views import process as process_view
    from functions.main_hub.views import process_controls as process_controls_view
    from functions.main_hub.views import results as results_view
    from functions.main_hub.views import setup as setup_view
    from functions.main_hub.views import setup_fields as setup_fields_view
    from functions.main_hub.views import setup_plate as setup_plate_view
    from functions.main_hub.views import setup_review as setup_review_view
    from functions.main_hub.views import setup_start as setup_start_view

    return (
        Path,
        STAGE_LABELS,
        CONTROL_OPTIONS,
        LAYOUT_FIELDS,
        PLATE_TYPE_OPTIONS,
        REFERENCE_OPTIONS,
        SELECTION_OPTIONS,
        RunHubWidget,
        base64,
        build_plot_config_draft,
        build_master_config_preview,
        build_plate_setup_preview,
        build_selective_pipeline_plan,
        cancel_pipeline_job,
        compare_plot_version,
        condition_plan_csv,
        condition_plan_markdown,
        condition_plan_table_markdown,
        config_view,
        datetime,
        discover_config_modules,
        discover_runs,
        enqueue_pipeline_job,
        embedded_report_view,
        embedded_report_revision,
        empty_condition_plan,
        generate_plot_svg,
        launch_template_designer,
        list_plot_versions,
        list_svg_plot_downloads,
        matching_source_files,
        mo,
        module_catalog_by_key,
        open_local_path,
        parse_master_config_draft,
        pipeline_submission,
        plot_versions_revision,
        plotting_params_yaml,
        prepare_embedded_report,
        prepare_well_editor_selection,
        process_view,
        process_controls_view,
        propose_setup,
        regenerate_report,
        read_pipeline_job_log,
        results_view,
        save_integrated_setup,
        setup_actions,
        setup_fields_view,
        setup_plate_view,
        setup_review_view,
        setup_session,
        setup_start_view,
        setup_view,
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
def _(list_svg_plot_downloads, selected_run):
    svg_listing_error = None
    try:
        svg_plot_downloads = (
            list_svg_plot_downloads(selected_run)
            if selected_run is not None
            else ()
        )
    except Exception as exc:
        svg_listing_error = str(exc)
        svg_plot_downloads = ()
    return svg_listing_error, svg_plot_downloads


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
def _(build_selective_pipeline_plan, job_refresh, selected_run):
    _plot_rerun_refresh_tick = job_refresh.value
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
def _(drive_source_files, process_controls_view, selected_run):
    process_controls = process_controls_view.build_process_controls(
        drive_source_files=drive_source_files,
        selected_run=selected_run,
    )
    notify_long_jobs = process_controls.notify_long_jobs
    pipeline_execution_mode = process_controls.execution_mode
    pipeline_stage_selector = process_controls.stage_selector
    primary_source = process_controls.primary_source
    process_confirm = process_controls.confirm
    secondary_source = process_controls.secondary_source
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
    drive_source_files,
    job_refresh,
    pipeline_execution_mode,
    pipeline_stage_selector,
    primary_source,
    secondary_source,
    selected_run,
):
    _pipeline_plan_refresh_tick = job_refresh.value
    drive_source_paths = {
        str(Path(source).expanduser().resolve())
        for source in drive_source_files
    }
    selected_source_paths = {
        str(Path(source).expanduser().resolve())
        for source in (primary_source.value, secondary_source.value)
        if source
    }
    pending_drive_file_count = len(drive_source_paths & selected_source_paths)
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
            pending_import_file_count=pending_drive_file_count,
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
def _(empty_condition_plan, mo):
    experimental_condition_plan_editor = mo.ui.data_editor(
        data=empty_condition_plan(6),
        label="Editable experimental conditions",
        editable_columns="all",
    )
    return (experimental_condition_plan_editor,)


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
def _(integrated_setup_mode, run_records, setup_start_view):
    _setup_start_widgets = setup_start_view.build_setup_start_widgets(
        mode=integrated_setup_mode.value,
        run_records=run_records,
    )
    integrated_clone_source = _setup_start_widgets.clone_source
    integrated_default_plate_type = _setup_start_widgets.default_plate_type
    integrated_edit_source = _setup_start_widgets.edit_source
    integrated_initialize_button = _setup_start_widgets.initialize
    integrated_plate_count = _setup_start_widgets.plate_count
    integrated_plate_format = _setup_start_widgets.plate_format
    integrated_setup_family = _setup_start_widgets.family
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
    condition_plan_csv,
    condition_plan_markdown,
    condition_plan_table_markdown,
    experimental_condition_plan_editor,
    integrated_setup_draft,
    integrated_setup_proposal,
    mo,
):
    condition_plan_name = (
        integrated_setup_draft.experiment_name
        if integrated_setup_draft is not None
        else (
            integrated_setup_proposal.experiment_name
            if integrated_setup_proposal is not None
            else "experiment"
        )
    )

    def _condition_plan_markdown_export():
        return condition_plan_markdown(
            experimental_condition_plan_editor.value,
            title=condition_plan_name,
        ).encode("utf-8")

    def _condition_plan_csv_export():
        return condition_plan_csv(experimental_condition_plan_editor.value)

    condition_plan_markdown_download = mo.download(
        data=_condition_plan_markdown_export,
        filename=f"{condition_plan_name}_condition_plan.md",
        mimetype="text/markdown",
        label="Download Markdown",
    )
    condition_plan_csv_download = mo.download(
        data=_condition_plan_csv_export,
        filename=f"{condition_plan_name}_condition_plan.csv",
        mimetype="text/csv",
        label="Download CSV",
    )
    condition_plan_downloads = mo.hstack(
        [condition_plan_markdown_download, condition_plan_csv_download],
        widths="equal",
        gap=1,
    )
    condition_plan_preview = mo.md(
        condition_plan_table_markdown(
            experimental_condition_plan_editor.value
        )
    )
    return condition_plan_downloads, condition_plan_preview


@app.cell
def _(
    integrated_default_plate_type,
    integrated_edit_source,
    integrated_initialize_button,
    integrated_plate_count,
    integrated_plate_format,
    integrated_setup_mode,
    integrated_setup_proposal,
    setup_session,
):
    setup_initialization_error = None
    setup_initialization_result = None
    if integrated_initialize_button.value:
        try:
            setup_initialization_result = setup_session.initialize_setup(
                mode=integrated_setup_mode.value,
                edit_source=integrated_edit_source.value,
                proposal=integrated_setup_proposal,
                plate_format=int(integrated_plate_format.value),
                plate_count=int(integrated_plate_count.value),
                default_plate_type=integrated_default_plate_type.value,
            )
        except Exception as exc:
            setup_initialization_error = str(exc)
    return setup_initialization_error, setup_initialization_result


@app.cell
def _(
    set_setup_checked_fields,
    set_setup_clipboard_feedback,
    set_setup_config_text,
    set_setup_draft,
    set_setup_plate,
    set_setup_selection,
    setup_initialization_error,
    setup_initialization_result,
):
    integrated_initialize_error = setup_initialization_error
    integrated_initialize_message = None
    if setup_initialization_result is not None:
        set_setup_config_text(setup_initialization_result.config_text)
        set_setup_draft(setup_initialization_result.draft)
        set_setup_checked_fields(())
        set_setup_clipboard_feedback(None)
        set_setup_plate(1)
        set_setup_selection(())
        integrated_initialize_message = setup_initialization_result.message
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
    set_setup_plate,
    set_setup_selection,
    setup_plate_view,
):
    def _select_plate(value):
        set_setup_plate(value)
        set_setup_selection(())

    integrated_plate_selector = setup_plate_view.build_plate_selector(
        draft=integrated_setup_draft,
        requested_plate=get_setup_plate(),
        on_change=_select_plate,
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
    integrated_plate_selector,
    integrated_remove_plate_button,
    integrated_setup_draft,
    setup_session,
):
    plate_resize_error = None
    plate_resize_result = None
    try:
        if integrated_add_plate_button.value:
            plate_resize_result = setup_session.add_setup_plate(
                integrated_setup_draft,
                plate_type=integrated_new_plate_type.value,
            )
        elif integrated_remove_plate_button.value:
            plate_resize_result = setup_session.remove_selected_setup_plate(
                integrated_setup_draft,
                plate=int(integrated_plate_selector.value),
            )
    except Exception as exc:
        plate_resize_error = str(exc)
    return plate_resize_error, plate_resize_result


@app.cell
def _(
    plate_resize_error,
    plate_resize_result,
    set_setup_draft,
    set_setup_plate,
    set_setup_selection,
):
    integrated_plate_resize_error = plate_resize_error
    integrated_plate_resize_message = None
    if plate_resize_result is not None:
        set_setup_draft(plate_resize_result.draft)
        set_setup_plate(plate_resize_result.selected_plate)
        set_setup_selection(())
        integrated_plate_resize_message = plate_resize_result.message
    return integrated_plate_resize_error, integrated_plate_resize_message

@app.cell
def _(
    get_setup_selection,
    integrated_plate_selector,
    integrated_setup_draft,
    setup_plate_view,
):
    plate_controls = setup_plate_view.build_setup_plate_widgets(
        draft=integrated_setup_draft,
        plate=int(integrated_plate_selector.value),
        selected_wells=get_setup_selection(),
    )
    integrated_plate_grid = plate_controls.grid
    integrated_plate_type = plate_controls.plate_type
    integrated_plate_type_button = plate_controls.apply_plate_type
    return (
        integrated_plate_grid,
        integrated_plate_type,
        integrated_plate_type_button,
    )


@app.cell
def _(
    integrated_plate_grid,
    integrated_plate_selector,
    integrated_setup_draft,
    prepare_well_editor_selection,
):
    selected_wells_for_editor = (
        tuple(integrated_plate_grid.selected_wells)
        if integrated_setup_draft is not None
        else ()
    )
    well_editor_selection = prepare_well_editor_selection(
        integrated_setup_draft,
        selected_wells_for_editor,
        plate=int(integrated_plate_selector.value),
    )
    integrated_selected_targets = well_editor_selection.targets
    return integrated_selected_targets, well_editor_selection


@app.cell
def _(
    CONTROL_OPTIONS,
    REFERENCE_OPTIONS,
    SELECTION_OPTIONS,
    setup_fields_view,
    well_editor_selection,
):
    well_editor_widgets = setup_fields_view.build_well_editor_widgets(
        well_editor_selection.values,
        available=well_editor_selection.available,
        control_options=CONTROL_OPTIONS,
        reference_options=REFERENCE_OPTIONS,
        selection_options=SELECTION_OPTIONS,
    )
    integrated_apply_button = well_editor_widgets.apply_values
    integrated_clear_button = well_editor_widgets.clear_values
    integrated_field_inputs = well_editor_widgets.field_inputs
    integrated_well_preset = well_editor_widgets.well_preset
    return (
        integrated_apply_button,
        integrated_clear_button,
        integrated_field_inputs,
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
    integrated_apply_button,
    integrated_clear_button,
    integrated_field_checks,
    integrated_field_inputs,
    integrated_plate_selector,
    integrated_plate_type,
    integrated_plate_type_button,
    integrated_selected_targets,
    integrated_well_preset,
    setup_actions,
):
    layout_action_request = None
    layout_action_request_error = None
    if (
        integrated_plate_type_button.value
        or integrated_apply_button.value
        or integrated_clear_button.value
    ):
        try:
            plate = int(integrated_plate_selector.value)
            targets = tuple(integrated_selected_targets)
            if integrated_plate_type_button.value:
                layout_action_request = setup_actions.ChangePlateTypeAction(
                    plate=plate,
                    plate_type=integrated_plate_type.value,
                    selected_targets=targets,
                )
            elif integrated_clear_button.value:
                layout_action_request = setup_actions.ClearWellValuesAction(
                    plate=plate,
                    targets=targets,
                )
            else:
                checked_fields = tuple(
                    field
                    for field, checkbox in integrated_field_checks.items()
                    if checkbox.value
                )
                field_values = {
                    field: integrated_field_inputs[field].value
                    for field in checked_fields
                }
                layout_action_request = setup_actions.ApplyWellValuesAction(
                    plate=plate,
                    targets=targets,
                    preset=integrated_well_preset.value,
                    checked_fields=checked_fields,
                    field_values=field_values,
                )
        except Exception as exc:
            layout_action_request_error = str(exc)
    return layout_action_request, layout_action_request_error


@app.cell
def _(
    integrated_setup_draft,
    layout_action_request,
    layout_action_request_error,
    set_setup_draft,
    set_setup_selection,
    setup_actions,
):
    integrated_layout_error = layout_action_request_error
    integrated_layout_message = None
    if layout_action_request is not None and not layout_action_request_error:
        try:
            action_result = setup_actions.perform_layout_action(
                integrated_setup_draft,
                layout_action_request,
            )
            set_setup_selection(action_result.selected_wells)
            set_setup_draft(action_result.draft)
            integrated_layout_message = action_result.message
        except Exception as exc:
            integrated_layout_error = str(exc)
    return integrated_layout_error, integrated_layout_message


@app.cell
def _(
    get_setup_keyboard_nonce,
    integrated_plate_grid,
    integrated_plate_selector,
    integrated_setup_clipboard,
    integrated_setup_draft,
    set_setup_clipboard,
    set_setup_clipboard_feedback,
    set_setup_draft,
    set_setup_keyboard_nonce,
    set_setup_selection,
    setup_actions,
):
    keyboard_action = dict(integrated_plate_grid.keyboard_action or {})
    keyboard_nonce = keyboard_action.get("nonce")
    if keyboard_nonce and keyboard_nonce != get_setup_keyboard_nonce():
        try:
            set_setup_keyboard_nonce(keyboard_nonce)
            clipboard_result = setup_actions.perform_clipboard_action(
                integrated_setup_draft,
                action=keyboard_action.get("action", ""),
                selected_wells=tuple(
                    keyboard_action.get("selected_wells", ())
                ),
                plate=int(integrated_plate_selector.value),
                clipboard=integrated_setup_clipboard,
            )
            if clipboard_result.clipboard is not None:
                set_setup_clipboard(clipboard_result.clipboard)
            if clipboard_result.draft is not None:
                set_setup_selection(clipboard_result.selected_wells)
                set_setup_draft(clipboard_result.draft)
            set_setup_clipboard_feedback(
                {
                    "kind": "success",
                    "message": clipboard_result.message,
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
def _(integrated_setup_draft, setup_review_view):
    _review_widgets = setup_review_view.build_setup_review_widgets(
        integrated_setup_draft
    )
    integrated_preview_button = _review_widgets.preview
    integrated_overwrite_name = _review_widgets.overwrite_name
    integrated_save_button = _review_widgets.save
    integrated_save_confirm = _review_widgets.confirm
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
    experimental_condition_plan_editor,
    integrated_edit_config_draft,
    integrated_edit_config_editor,
    integrated_overwrite_name,
    integrated_save_button,
    integrated_save_confirm,
    integrated_setup_draft,
    integrated_workbook_preview,
    mo,
    save_integrated_setup,
    setup_session,
):
    integrated_save_error = None
    integrated_save_result = None
    if integrated_save_button.value:
        try:
            save_spec = setup_session.prepare_setup_save(
                draft=integrated_setup_draft,
                workbook_preview=integrated_workbook_preview,
                confirmed=integrated_save_confirm.value,
                overwrite_name=integrated_overwrite_name.value,
                edit_config_draft=integrated_edit_config_draft,
                edit_config_text=integrated_edit_config_editor.value,
            )
            is_edit = integrated_setup_draft.mode == "edit"
            with mo.status.spinner(
                title=f"Saving {integrated_setup_draft.experiment_name}",
                subtitle=(
                    "Replacing setup files while preserving run data and outputs."
                    if is_edit
                    else "Writing the run folder and starter files atomically."
                ),
            ):
                integrated_save_result = save_integrated_setup(
                    integrated_setup_draft,
                    master_config_text=save_spec.master_config_text,
                    condition_plan_rows=(
                        experimental_condition_plan_editor.value
                    ),
                    overwrite_existing=save_spec.overwrite_existing,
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
def _(config_modules, config_view):
    config_controls = config_view.build_config_selection_widgets(
        config_modules
    )
    config_analysis_selector = config_controls.analysis_selector
    config_import_selector = config_controls.import_selector
    config_plotting_selector = config_controls.plotting_selector
    config_transform_selector = config_controls.transform_selector
    config_write_button = config_controls.write_button
    config_write_confirm = config_controls.write_confirm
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
    drive_source_files,
    enqueue_pipeline_job,
    notify_long_jobs,
    pipeline_plan,
    pipeline_submission,
    primary_source,
    process_button,
    process_confirm,
    secondary_source,
    selected_run,
):
    pipeline_job = None
    pipeline_error = None
    queued_sources = ()
    if process_button.value:
        try:
            submission = pipeline_submission.prepare_pipeline_submission(
                selected_run=selected_run,
                pipeline_plan=pipeline_plan,
                confirmed=process_confirm.value,
                primary_source=primary_source.value,
                secondary_source=secondary_source.value,
                drive_source_files=drive_source_files,
            )
            queued_sources = submission.source_files
            pipeline_job = enqueue_pipeline_job(
                submission.run,
                stages=submission.stages,
                source_files=submission.source_files,
                copy_sources=submission.copy_sources,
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
    embedded_report_view,
    embedded_report_revision,
    get_embedded_report,
    job_refresh,
    prepare_embedded_report,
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
            set_embedded_report(
                embedded_report_view.prepare_embedded_report_state(
                    selected_run,
                    _revision,
                    prepare_embedded_report,
                )
            )
        elif _revision is None and _embedded_report_state[0] is not None:
            set_embedded_report((None, "", None, ()))
    return


@app.cell
def _(RunHubWidget, get_embedded_report, mo, svg_plot_downloads):
    embedded_report_state = get_embedded_report()
    embedded_report_error = embedded_report_state[2]
    _download_key_counts = {}
    for _download in svg_plot_downloads:
        _download_key_counts[_download.key] = (
            _download_key_counts.get(_download.key, 0) + 1
        )
    _card_downloads = {}
    for _download in svg_plot_downloads:
        _entry = {
            "id": _download.id,
            "filename": _download.svg_path.name,
        }
        _card_downloads[_download.id] = _entry
        if _download_key_counts[_download.key] == 1:
            _card_downloads[_download.key] = _entry

    run_hub_widget = (
        mo.ui.anywidget(
            RunHubWidget(
                report_html=embedded_report_state[1],
                downloads=_card_downloads,
                height=1200,
            )
        )
        if embedded_report_state[1]
        else None
    )
    embedded_run_hub = (
        run_hub_widget
        if run_hub_widget is not None
        else mo.callout(
            "This run has no experiment_hub.html yet. Queue Reporting or "
            "regenerate the report to display it here.",
            kind="info",
        )
    )
    return (
        embedded_report_error,
        embedded_report_state,
        embedded_run_hub,
        run_hub_widget,
    )


@app.cell
def _(base64, generate_plot_svg, run_hub_widget, selected_run):
    svg_download_error = None
    if run_hub_widget is not None and selected_run is not None:
        _request = dict(run_hub_widget.download_request or {})
        _response = dict(run_hub_widget.download_response or {})
        _nonce = _request.get("nonce")
        if _nonce and _response.get("nonce") != _nonce:
            try:
                _svg_path = generate_plot_svg(
                    selected_run,
                    str(_request.get("download_id") or ""),
                )
                _response = {
                    "nonce": _nonce,
                    "filename": _svg_path.name,
                    "base64": base64.b64encode(_svg_path.read_bytes()).decode(
                        "ascii"
                    ),
                }
            except Exception as exc:
                _response = {
                    "nonce": _nonce,
                    "error": str(exc),
                }
            run_hub_widget.widget.download_response = _response
        svg_download_error = _response.get("error")
    return (svg_download_error,)


@app.cell
def _(
    get_plot_versions_state,
    job_refresh,
    list_plot_versions,
    plot_versions_revision,
    selected_run,
    set_plot_versions_state,
):
    _plot_version_refresh_tick = job_refresh.value
    _current_version_state = get_plot_versions_state()
    _run_name = selected_run.name if selected_run is not None else None
    _version_signature = (
        plot_versions_revision(selected_run)
        if selected_run is not None
        else (None, ())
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
def _(results_view, selected_plot_comparison):
    plot_comparison_view = results_view.render_plot_comparison(
        selected_plot_comparison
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
    pipeline_jobs,
    process_controls_view,
    set_selected_job_id,
):
    _selected_job_controls = process_controls_view.build_selected_job_controls(
        pipeline_jobs,
        requested_job_id=get_selected_job_id(),
        on_change=set_selected_job_id,
    )
    cancel_job_button = _selected_job_controls.cancel
    selected_job_selector = _selected_job_controls.selector
    selected_pipeline_job = _selected_job_controls.selected_job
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
def _(
    integrated_initialize_error,
    integrated_initialize_message,
    integrated_proposal_error,
    integrated_setup_draft,
    integrated_setup_mode,
    integrated_setup_proposal,
    setup_view,
):
    setup_identity_state = setup_view.SetupIdentityState(
        mode=integrated_setup_mode.value,
        proposal_error=integrated_proposal_error,
        proposal=integrated_setup_proposal,
        initialize_error=integrated_initialize_error,
        initialize_message=integrated_initialize_message,
        draft=integrated_setup_draft,
    )
    return (setup_identity_state,)


@app.cell
def _(
    integrated_clone_source,
    integrated_default_plate_type,
    integrated_edit_source,
    integrated_initialize_button,
    integrated_plate_count,
    integrated_plate_format,
    integrated_setup_date,
    integrated_setup_family,
    integrated_setup_mode,
    setup_view,
):
    setup_start_controls = setup_view.SetupStartControls(
        mode=integrated_setup_mode,
        run_date=integrated_setup_date,
        family=integrated_setup_family,
        clone_source=integrated_clone_source,
        edit_source=integrated_edit_source,
        plate_format=integrated_plate_format,
        plate_count=integrated_plate_count,
        default_plate_type=integrated_default_plate_type,
        initialize=integrated_initialize_button,
    )
    return (setup_start_controls,)


@app.cell
def _(
    integrated_clipboard_feedback,
    integrated_layout_error,
    integrated_layout_message,
    integrated_plate_resize_error,
    integrated_plate_resize_message,
    integrated_selected_targets,
    integrated_setup_clipboard,
    setup_view,
):
    setup_layout_state = setup_view.SetupLayoutState(
        layout_error=integrated_layout_error,
        layout_message=integrated_layout_message,
        resize_error=integrated_plate_resize_error,
        resize_message=integrated_plate_resize_message,
        clipboard_feedback=integrated_clipboard_feedback,
        clipboard=integrated_setup_clipboard,
        selected_targets=integrated_selected_targets,
    )
    return (setup_layout_state,)


@app.cell
def _(
    condition_plan_downloads,
    condition_plan_preview,
    experimental_condition_plan_editor,
    integrated_add_plate_button,
    integrated_apply_button,
    integrated_check_all_button,
    integrated_clear_button,
    integrated_field_checks,
    integrated_field_inputs,
    integrated_new_plate_type,
    integrated_plate_grid,
    integrated_plate_selector,
    integrated_plate_type,
    integrated_plate_type_button,
    integrated_remove_plate_button,
    integrated_well_preset,
    setup_view,
):
    setup_layout_controls = setup_view.SetupLayoutControls(
        condition_plan_editor=experimental_condition_plan_editor,
        condition_plan_downloads=condition_plan_downloads,
        condition_plan_preview=condition_plan_preview,
        plate_grid=integrated_plate_grid,
        plate_selector=integrated_plate_selector,
        plate_type=integrated_plate_type,
        apply_plate_type=integrated_plate_type_button,
        new_plate_type=integrated_new_plate_type,
        add_plate=integrated_add_plate_button,
        remove_plate=integrated_remove_plate_button,
        well_preset=integrated_well_preset,
        check_all=integrated_check_all_button,
        field_checks=integrated_field_checks,
        field_inputs=integrated_field_inputs,
        apply_values=integrated_apply_button,
        clear_values=integrated_clear_button,
    )
    return (setup_layout_controls,)


@app.cell
def _(
    integrated_edit_config_draft,
    integrated_edit_config_error,
    integrated_preview_error,
    integrated_save_error,
    integrated_save_result,
    integrated_workbook_preview,
    setup_view,
):
    setup_review_state = setup_view.SetupReviewState(
        edit_config_error=integrated_edit_config_error,
        edit_config_draft=integrated_edit_config_draft,
        preview_error=integrated_preview_error,
        workbook_preview=integrated_workbook_preview,
        save_error=integrated_save_error,
        save_result=integrated_save_result,
    )
    return (setup_review_state,)


@app.cell
def _(
    integrated_edit_config_editor,
    integrated_overwrite_name,
    integrated_preview_button,
    integrated_save_button,
    integrated_save_confirm,
    setup_view,
):
    setup_review_controls = setup_view.SetupReviewControls(
        edit_config_editor=integrated_edit_config_editor,
        preview=integrated_preview_button,
        save_confirm=integrated_save_confirm,
        overwrite_name=integrated_overwrite_name,
        save=integrated_save_button,
    )
    return (setup_review_controls,)


@app.cell
def _(
    setup_identity_state,
    setup_layout_controls,
    setup_layout_state,
    setup_review_controls,
    setup_review_state,
    setup_start_controls,
    setup_view,
):
    integrated_setup_panel = setup_view.render_integrated_setup(
        setup_identity_state,
        setup_start_controls,
        setup_layout_state,
        setup_layout_controls,
        setup_review_state,
        setup_review_controls,
    )
    return (integrated_setup_panel,)


@app.cell
def _(mo, selected_run):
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
    return (selected_summary,)


@app.cell
def _(
    setup_button,
    setup_error,
    setup_launch,
    setup_name,
    setup_plate_format,
    setup_view,
):
    legacy_setup_panel = setup_view.render_legacy_setup(
        setup_button=setup_button,
        setup_error=setup_error,
        setup_launch=setup_launch,
        setup_name=setup_name,
        setup_plate_format=setup_plate_format,
    )
    return (legacy_setup_panel,)


@app.cell
def _(
    config_draft,
    config_draft_error,
    config_preview_error,
    config_selected_rows,
    config_view,
    config_write_error,
    config_write_result,
):
    config_builder_state = config_view.ConfigBuilderState(
        draft=config_draft,
        draft_error=config_draft_error,
        preview_error=config_preview_error,
        selected_rows=config_selected_rows,
        write_error=config_write_error,
        write_result=config_write_result,
    )
    return (config_builder_state,)


@app.cell
def _(
    config_analysis_selector,
    config_import_selector,
    config_plotting_selector,
    config_preview_editor,
    config_transform_selector,
    config_view,
    config_write_button,
    config_write_confirm,
):
    config_builder_controls = config_view.ConfigBuilderControls(
        analysis_selector=config_analysis_selector,
        import_selector=config_import_selector,
        plotting_selector=config_plotting_selector,
        preview_editor=config_preview_editor,
        transform_selector=config_transform_selector,
        write_button=config_write_button,
        write_confirm=config_write_confirm,
    )
    return (config_builder_controls,)


@app.cell
def _(config_builder_controls, config_builder_state, config_view):
    config_builder_panel = config_view.render_config_builder(
        config_builder_state,
        config_builder_controls,
    )
    return (config_builder_panel,)


@app.cell
def _(
    config_builder_panel,
    integrated_setup_panel,
    legacy_setup_panel,
    mo,
):
    setup_panel = mo.vstack(
        [
            integrated_setup_panel,
            mo.md("---"),
            config_builder_panel,
            mo.md("---"),
            legacy_setup_panel,
        ],
        gap=1,
    )
    return (setup_panel,)


@app.cell
def _(
    drive_source_files,
    notify_long_jobs,
    pipeline_error,
    pipeline_execution_mode,
    pipeline_job,
    pipeline_plan,
    pipeline_stage_selector,
    primary_source,
    process_view,
    process_button,
    process_confirm,
    queued_sources,
    secondary_source,
    selected_run,
):
    pipeline_execution_panel = process_view.render_pipeline_execution(
        process_view.PipelineExecutionState(
            has_selected_run=selected_run is not None,
            pipeline_error=pipeline_error,
            pipeline_job=pipeline_job,
            pipeline_plan=pipeline_plan,
            queued_source_names=tuple(path.name for path in queued_sources),
            source_count=len(drive_source_files),
        ),
        process_view.PipelineExecutionControls(
            confirm=process_confirm,
            execution_mode=pipeline_execution_mode,
            notify_long_jobs=notify_long_jobs,
            primary_source=primary_source,
            process=process_button,
            secondary_source=secondary_source,
            stage_selector=pipeline_stage_selector,
        ),
    )
    return (pipeline_execution_panel,)


@app.cell
def _(
    cancel_job_button,
    cancel_job_error,
    cancel_job_result,
    job_refresh,
    job_search,
    job_status_filter,
    pipeline_job_rows,
    pipeline_plan,
    process_view,
    selected_job_log,
    selected_job_selector,
    selected_pipeline_job,
):
    job_management_panel = process_view.render_job_management(
        process_view.JobManagementState(
            cancel_error=cancel_job_error,
            cancel_result=cancel_job_result,
            job_rows=pipeline_job_rows,
            pipeline_plan=pipeline_plan,
            selected_job=selected_pipeline_job,
            selected_job_log=selected_job_log,
        ),
        process_view.JobManagementControls(
            cancel=cancel_job_button,
            refresh=job_refresh,
            search=job_search,
            selected_job=selected_job_selector,
            status_filter=job_status_filter,
        ),
    )
    return (job_management_panel,)


@app.cell
def _(job_management_panel, pipeline_execution_panel, process_view):
    process_panel = process_view.render_process_workspace(
        pipeline_execution_panel,
        job_management_panel,
    )
    return (process_panel,)


@app.cell
def _(
    open_error,
    open_message,
    results_view,
    run_rows,
):
    browse_notice, run_table = results_view.render_run_list(
        results_view.RunListState(
            open_error=open_error,
            open_message=open_message,
            rows=run_rows,
        )
    )
    return browse_notice, run_table


@app.cell
def _(
    embedded_report_error,
    embedded_run_hub,
    results_view,
    svg_download_error,
    svg_listing_error,
):
    embedded_report_panel = results_view.render_run_hub(
        results_view.RunHubState(
            error=embedded_report_error,
            report=embedded_run_hub,
            svg_error=svg_listing_error or svg_download_error,
        )
    )
    return (embedded_report_panel,)


@app.cell
def _(
    notify_long_jobs,
    plot_config_draft,
    plot_config_draft_error,
    plot_params_editor,
    plot_params_error,
    plot_rerun_confirm,
    plot_rerun_error,
    plot_rerun_job,
    plot_rerun_plan,
    queue_plot_rerun_button,
    reload_plot_params_button,
    results_view,
):
    plot_rerun_panel = results_view.render_plot_rerun(
        results_view.PlotRerunState(
            config_draft=plot_config_draft,
            config_draft_error=plot_config_draft_error,
            params_error=plot_params_error,
            rerun_error=plot_rerun_error,
            rerun_job=plot_rerun_job,
            rerun_plan=plot_rerun_plan,
        ),
        results_view.PlotRerunControls(
            confirm=plot_rerun_confirm,
            editor=plot_params_editor,
            notify_long_jobs=notify_long_jobs,
            queue=queue_plot_rerun_button,
            reload=reload_plot_params_button,
        ),
    )
    return (plot_rerun_panel,)


@app.cell
def _(
    comparison_plot_selector,
    plot_comparison_view,
    plot_restore_error,
    plot_restore_job,
    plot_version_rows,
    plot_version_selector,
    queue_plot_restore_button,
    results_view,
    restore_plot_version_confirm,
    selected_plot_version,
):
    plot_compare_panel = results_view.render_plot_compare(
        results_view.PlotCompareState(
            comparison_view=plot_comparison_view,
            restore_error=plot_restore_error,
            restore_job=plot_restore_job,
            selected_version=selected_plot_version,
            version_rows=plot_version_rows,
        ),
        results_view.PlotCompareControls(
            comparison_selector=comparison_plot_selector,
            queue_restore=queue_plot_restore_button,
            restore_confirm=restore_plot_version_confirm,
            version_selector=plot_version_selector,
        ),
    )
    return (plot_compare_panel,)


@app.cell
def _(
    browse_notice,
    embedded_report_panel,
    open_folder_button,
    open_hub_button,
    plot_compare_panel,
    plot_rerun_panel,
    regenerate_button,
    report_error,
    report_result,
    results_view,
    results_tabs,
    run_table,
):
    active_results_tab = results_tabs.value
    browse_panel = results_view.render_results_workspace(
        results_view.ResultsWorkspaceState(
            active_tab=active_results_tab,
            browse_notice=browse_notice,
            report_error=report_error,
            report_result=report_result,
        ),
        results_view.ResultsWorkspaceControls(
            open_folder=open_folder_button,
            open_hub=open_hub_button,
            regenerate=regenerate_button,
            tabs=results_tabs,
        ),
        results_view.ResultsPanels(
            plot_compare=plot_compare_panel,
            plot_rerun=plot_rerun_panel,
            run_hub=embedded_report_panel,
            runs=run_table,
        ),
    )
    return (browse_panel,)


@app.cell
def _(
    browse_panel,
    mo,
    process_panel,
    refresh_runs,
    run_selector,
    selected_summary,
    setup_panel,
    workflow_tabs,
):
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
