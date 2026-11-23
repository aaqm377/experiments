#!/usr/bin/env python3
"""Local Marimo control surface for experiment setup, processing, and browsing."""

import marimo

__generated_with = "0.23.14"
app = marimo.App(width="full", css_file="functions/main_hub/views/plot_editor.css")


@app.cell
def _():
    from datetime import datetime
    from pathlib import Path

    import marimo as mo

    from functions.data_analysis.fit_core import supported_fit_families
    from functions.pipeline_stages import STAGE_LABELS
    from functions.experiment_records.record_editor import (
        EDITABLE_ENTRY_SECTIONS,
        EDITABLE_TEXT_SECTIONS,
        RecordEditError,
        RecordEntry,
        RecordField,
        RecordUpdate,
        load_experiment_record,
        merge_conclusion_evidence,
        new_record_entry,
        plan_record_update,
        write_record_update,
    )
    from functions.experiment_records.manual_evidence import (
        InteractiveFitSvg,
        ManualEvidenceError,
        PlotIterationSvg,
        list_downloaded_svgs,
        list_plot_iteration_svgs,
        plan_interactive_fit_evidence,
        plan_manual_svg_evidence,
        plan_plot_iteration_evidence,
        write_manual_svg_evidence,
    )
    from functions.experiment_records.interactive_fit_evidence import (
        InteractiveFitEvidenceError,
        export_interactive_fit,
        list_interactive_fit_records,
        list_interactive_fit_svgs,
    )
    from functions.experiment_records.study_records import (
        EDITABLE_SECTIONS as STUDY_EDITABLE_SECTIONS,
        StudyRecordConflictError,
        StudyRecordError,
        StudyUpdate,
        load_family_study,
        plan_study_create,
        plan_study_update,
        source_from_dossier,
        write_study_create,
        write_study_update,
    )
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
        normalize_condition_plan,
    )
    from functions.main_hub.family_browser import (
        FamilyDossierError,
        discover_family_dossiers,
        select_family_dossier,
    )
    from functions.main_hub.synthesis_browser import (
        FamilySynthesisSnapshotError,
        discover_family_synthesis_snapshots,
        select_family_synthesis_snapshot,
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
    from functions.main_hub.lifecycle import describe_experiment_lifecycle
    from functions.main_hub.interactive_curve_fit import (
        CurveFitCatalogError,
        calculate_curve_fit,
        curve_fit_catalog_readiness,
        load_curve_fit_catalog,
        load_curve_fit_series,
        plotly_x_range,
        snap_curve_fit_time_selection,
    )
    from functions.main_hub.interactive_fit_records import (
        InteractiveFitRecordError,
        save_interactive_fit_record,
    )
    from functions.main_hub.interactive_fit_reload import (
        interactive_fit_defaults, interactive_fit_reload_notice, restored_fit_computation,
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
        generate_plot_svg,
        list_plot_versions,
        list_svg_plot_downloads,
        plot_versions_revision,
        plotting_params_yaml,
    )
    from functions.main_hub.plot_previews import (
        list_plot_previews,
        prepare_plot_previews,
    )
    from functions.main_hub.plot_editor import (
        PlotEditorError,
        list_editable_plot_recipes,
        nearest_bar_timepoint,
        plot_editor_bar_timepoints,
        plot_editor_condition_filter_message,
        plot_editor_conditions,
        condition_style_validation_errors,
        plot_editor_defaults,
        plot_editor_fields_from_recreation,
        preview_plot_editor,
        save_plot_editor_preview,
        list_plot_editor_recreation_sources,
        select_editable_plot_recipe,
        select_plot_editor_recreation_source,
    )
    from functions.plotting.legend_labels import legend_field_options
    from functions.main_hub.plot_recompute import (
        PlotRecomputeError,
        build_plot_recompute_draft,
        list_plot_recompute_targets,
        plot_recompute_params_yaml,
        select_plot_recompute_target,
    )
    from functions.main_hub.run_artifacts import describe_run_artifacts
    from functions.main_hub.search import (
        build_workspace_search_index,
        search_workspace,
        select_search_result,
    )
    from functions.main_hub.workspace import (
        HUB_TAB_LABELS,
        HubName,
        WorkspaceRoute,
        hub_from_tab_label,
        option_label_for_value,
    )
    from functions.main_hub.views import config as config_view
    from functions.main_hub.views import interactive_curve_fit as interactive_curve_fit_view
    from functions.main_hub.views import run_artifacts as run_artifacts_view
    from functions.main_hub.views import plot_editor as plot_editor_view
    from functions.main_hub.views import lifecycle as lifecycle_view
    from functions.main_hub.views import process as process_view
    from functions.main_hub.views import process_controls as process_controls_view
    from functions.main_hub.views import record_editor as record_editor_view
    from functions.main_hub.views import results as results_view
    from functions.main_hub.views import setup as setup_view
    from functions.main_hub.views import setup_fields as setup_fields_view
    from functions.main_hub.views import setup_plate as setup_plate_view
    from functions.main_hub.views import setup_review as setup_review_view
    from functions.main_hub.views import setup_start as setup_start_view
    from functions.main_hub.views import search as search_view
    from functions.main_hub.views import study as study_view
    from functions.main_hub.views import study_editor as study_editor_view

    return (
        Path,
        STAGE_LABELS,
        EDITABLE_ENTRY_SECTIONS,
        EDITABLE_TEXT_SECTIONS,
        CONTROL_OPTIONS,
        CurveFitCatalogError,
        calculate_curve_fit,
        InteractiveFitEvidenceError,
        InteractiveFitRecordError,
        InteractiveFitSvg,
        FamilyDossierError,
        FamilySynthesisSnapshotError,
        HUB_TAB_LABELS,
        HubName,
        LAYOUT_FIELDS,
        PLATE_TYPE_OPTIONS,
        REFERENCE_OPTIONS,
        SELECTION_OPTIONS,
        PlotEditorError,
        PlotRecomputeError,
        RecordEditError,
        ManualEvidenceError,
        PlotIterationSvg,
        RecordEntry,
        RecordField,
        RecordUpdate,
        STUDY_EDITABLE_SECTIONS,
        StudyRecordConflictError,
        StudyRecordError,
        StudyUpdate,
        WorkspaceRoute,
        build_workspace_search_index,
        curve_fit_catalog_readiness,
        build_plot_config_draft,
        build_plot_recompute_draft,
        build_master_config_preview,
        build_plate_setup_preview,
        build_selective_pipeline_plan,
        cancel_pipeline_job,
        compare_plot_version,
        condition_plan_csv,
        condition_plan_markdown,
        condition_plan_table_markdown,
        config_view,
        describe_experiment_lifecycle,
        datetime,
        discover_config_modules,
        discover_family_dossiers,
        discover_family_synthesis_snapshots,
        discover_runs,
        enqueue_pipeline_job,
        describe_run_artifacts,
        empty_condition_plan,
        normalize_condition_plan,
        generate_plot_svg,
        hub_from_tab_label,
        launch_template_designer,
        lifecycle_view,
        list_plot_previews,
        list_plot_versions,
        list_plot_recompute_targets,
        list_svg_plot_downloads,
        load_experiment_record,
        load_curve_fit_catalog,
        load_curve_fit_series,
        load_family_study,
        list_downloaded_svgs,
        list_interactive_fit_records,
        list_interactive_fit_svgs,
        list_plot_iteration_svgs,
        matching_source_files,
        merge_conclusion_evidence,
        mo,
        module_catalog_by_key,
        new_record_entry,
        open_local_path,
        option_label_for_value,
        parse_master_config_draft,
        pipeline_submission,
        plot_versions_revision,
        plotting_params_yaml,
        plot_editor_defaults,
        plot_recompute_params_yaml,
        legend_field_options,
        plot_editor_fields_from_recreation,
        plot_editor_view,
        prepare_plot_previews,
        preview_plot_editor,
        plan_record_update,
        plan_interactive_fit_evidence,
        plan_manual_svg_evidence,
        plan_plot_iteration_evidence,
        plan_study_create,
        plan_study_update,
        prepare_well_editor_selection,
        process_view,
        process_controls_view,
        record_editor_view,
        propose_setup,
        regenerate_report,
        read_pipeline_job_log,
        results_view,
        run_artifacts_view,
        list_editable_plot_recipes,
        list_plot_editor_recreation_sources,
        nearest_bar_timepoint,
        plot_editor_bar_timepoints,
        plot_editor_condition_filter_message,
        plot_editor_conditions,
        condition_style_validation_errors,
        plotly_x_range,
        export_interactive_fit,
        save_integrated_setup,
        search_view,
        search_workspace,
        save_interactive_fit_record,
        interactive_fit_defaults,
        interactive_fit_reload_notice,
        restored_fit_computation,
        setup_actions,
        setup_fields_view,
        setup_plate_view,
        setup_review_view,
        setup_session,
        setup_start_view,
        setup_view,
        select_family_dossier,
        select_family_synthesis_snapshot,
        select_editable_plot_recipe,
        select_plot_editor_recreation_source,
        select_plot_recompute_target,
        select_search_result,
        source_from_dossier,
        snap_curve_fit_time_selection,
        supported_fit_families,
        list_pipeline_jobs,
        study_view,
        study_editor_view,
        interactive_curve_fit_view,
        write_master_config,
        save_plot_editor_preview,
        write_manual_svg_evidence,
        write_record_update,
        write_study_create,
        write_study_update,
    )


@app.cell
def _(mo):
    get_selected_job_id, set_selected_job_id = mo.state(None)
    return get_selected_job_id, set_selected_job_id


@app.cell
def _(mo):
    get_plot_params_state, set_plot_params_state = mo.state((None, ""))
    get_plot_recompute_params_state, set_plot_recompute_params_state = mo.state(
        (None, None, "")
    )
    get_plot_versions_state, set_plot_versions_state = mo.state(
        (None, (), ())
    )
    return (
        get_plot_params_state,
        get_plot_recompute_params_state,
        get_plot_versions_state,
        set_plot_params_state,
        set_plot_recompute_params_state,
        set_plot_versions_state,
    )


@app.cell
def _(mo):
    get_plot_editor_feedback, set_plot_editor_feedback = mo.state(
        (None, None, None)
    )
    get_plot_editor_conditions_state, set_plot_editor_conditions_state = mo.state(
        (None, (), False)
    )
    get_plot_editor_bar_timepoint_state, set_plot_editor_bar_timepoint_state = mo.state(
        (None, None)
    )
    get_plot_editor_preview_state, set_plot_editor_preview_state = mo.state(
        (None, None, None)
    )
    return (
        get_plot_editor_bar_timepoint_state,
        get_plot_editor_conditions_state,
        get_plot_editor_feedback,
        get_plot_editor_preview_state,
        set_plot_editor_bar_timepoint_state,
        set_plot_editor_conditions_state,
        set_plot_editor_feedback,
        set_plot_editor_preview_state,
    )


@app.cell
def _(mo):
    """Track only artifact-changing jobs so plot controls do not go stale."""
    get_plot_catalog_refresh_state, set_plot_catalog_refresh_state = mo.state(
        (None, 0)
    )
    return get_plot_catalog_refresh_state, set_plot_catalog_refresh_state


@app.cell
def _(HUB_TAB_LABELS, HubName, get_workspace_tab, mo, set_workspace_tab):
    workspace_tabs = mo.ui.tabs(
        {
            HUB_TAB_LABELS[HubName.EXPERIMENT]: "",
            HUB_TAB_LABELS[HubName.RUN]: "",
            HUB_TAB_LABELS[HubName.STUDY]: "",
            HUB_TAB_LABELS[HubName.PLASMID]: "",
        },
        value=get_workspace_tab(),
        lazy=False,
        on_change=set_workspace_tab,
    )
    return (workspace_tabs,)


@app.cell
def _(get_experiment_tab, mo, set_experiment_tab):
    experiment_tabs = mo.ui.tabs(
        {
            "Set up a new run": "",
            "Process a run": "",
        },
        value=get_experiment_tab(),
        lazy=False,
        on_change=set_experiment_tab,
    )
    return (experiment_tabs,)


@app.cell
def _(HUB_TAB_LABELS, HubName, mo):
    get_experiment_tab, set_experiment_tab = mo.state("Set up a new run")
    get_run_catalog_revision, set_run_catalog_revision = mo.state(0)
    get_selected_run_name, set_selected_run_name = mo.state(None)
    get_workspace_tab, set_workspace_tab = mo.state(
        HUB_TAB_LABELS[HubName.EXPERIMENT]
    )
    return (
        get_experiment_tab,
        get_run_catalog_revision,
        get_selected_run_name,
        get_workspace_tab,
        set_experiment_tab,
        set_run_catalog_revision,
        set_selected_run_name,
        set_workspace_tab,
    )


@app.cell
def _(mo):
    """Persist the Study Hub family choice independently of the run choice."""

    get_study_family_id, set_study_family_id = mo.state(None)
    return get_study_family_id, set_study_family_id


@app.cell
def _(mo):
    get_workspace_search_selection, set_workspace_search_selection = mo.state(None)
    return get_workspace_search_selection, set_workspace_search_selection


@app.cell
def _(WorkspaceRoute, hub_from_tab_label, workspace_tabs):
    workspace_route = WorkspaceRoute(hub=hub_from_tab_label(workspace_tabs.value))
    return (workspace_route,)


@app.cell
def _(mo):
    results_tabs = mo.ui.tabs(
        {
            "Run hub": "",
            "Edit a plot": "",
            "Interactive Curve Fit": "",
            "Experiment record": "",
            "Rerun graphs": "",
            "Recompute data": "",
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
def _(discover_runs, get_run_catalog_revision, refresh_runs):
    """Refresh the run catalog only on its own explicit lifecycle signals."""

    _refresh_tick = refresh_runs.value
    _catalog_revision = get_run_catalog_revision()
    run_records = discover_runs()
    run_rows = [record.table_row() for record in run_records]
    return run_records, run_rows


@app.cell
def _(
    get_selected_run_name,
    mo,
    option_label_for_value,
    run_records,
    set_selected_run_name,
):
    run_options = {
        f"{record.name} · {record.status}": record.name
        for record in run_records
    }
    default_run_label = option_label_for_value(
        run_options,
        get_selected_run_name(),
    )
    run_selector = mo.ui.dropdown(
        options=run_options,
        value=default_run_label,
        allow_select_none=False,
        searchable=True,
        label="Selected experiment",
        full_width=True,
        disabled=not run_options,
        on_change=set_selected_run_name,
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
def _(mo):
    plot_catalog_reload_button = mo.ui.run_button(
        label="Reload current plots",
        kind="neutral",
        full_width=True,
    )
    return (plot_catalog_reload_button,)


@app.cell
def _(job_refresh, list_pipeline_jobs, selected_run):
    """Read completed jobs for the selected run without job-table filters."""
    _job_refresh_tick = job_refresh.value
    plot_catalog_jobs = (
        list_pipeline_jobs(run_name=selected_run.name)
        if selected_run is not None
        else ()
    )
    return (plot_catalog_jobs,)


@app.cell
def _(
    get_plot_catalog_refresh_state,
    plot_catalog_jobs,
    plot_catalog_reload_button,
    selected_run,
    set_plot_catalog_refresh_state,
):
    """Advance the catalog only after a completed Plotting job or explicit reload."""
    _completed_plot_jobs = tuple(
        (job.id, job.completed_at)
        for job in plot_catalog_jobs
        if job.status == "succeeded" and "plotting" in job.stages
    )
    _refresh_signature = (
        selected_run.name if selected_run is not None else None,
        _completed_plot_jobs,
        plot_catalog_reload_button.value,
    )
    _last_signature, _revision = get_plot_catalog_refresh_state()
    if _refresh_signature != _last_signature:
        set_plot_catalog_refresh_state((_refresh_signature, _revision + 1))
    return


@app.cell
def _(get_plot_catalog_refresh_state):
    plot_catalog_revision = get_plot_catalog_refresh_state()[1]
    return (plot_catalog_revision,)


@app.cell
def _(list_svg_plot_downloads, plot_catalog_revision, selected_run):
    _catalog_revision = plot_catalog_revision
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
def _(list_plot_previews, selected_run, svg_plot_downloads):
    gallery_catalog = (
        list_plot_previews(selected_run, svg_plot_downloads)
        if selected_run is not None
        else ()
    )
    return (gallery_catalog,)


@app.cell
def _(gallery_catalog, mo):
    def _options(all_label, values):
        return {
            all_label: "",
            **{value: value for value in sorted(values, key=str.casefold)},
        }

    plot_gallery_search = mo.ui.text(
        placeholder="Search title, number, key, or filter metadata",
        label="Search plots",
        full_width=True,
        debounce=250,
    )
    _plot_set_options = _options(
        "All plot sets",
        {preview.plot_set for preview in gallery_catalog},
    )
    _condition_scope_options = _options(
        "All condition scopes",
        {preview.condition_scope for preview in gallery_catalog},
    )
    _plot_type_options = _options(
        "All plot types",
        {preview.plot_type for preview in gallery_catalog},
    )
    _data_display_options = _options(
        "All data displays",
        {preview.data_display for preview in gallery_catalog},
    )
    _axis_scale_options = _options(
        "All Y-axis scales",
        {preview.axis_scale for preview in gallery_catalog},
    )
    _normalization_options = _options(
        "All temporal normalizations",
        {preview.normalization_basis for preview in gallery_catalog},
    )
    plot_gallery_plot_set = mo.ui.dropdown(
        options=_plot_set_options,
        value=next(iter(_plot_set_options)),
        label="Plot set",
        full_width=True,
        disabled=not gallery_catalog,
    )
    plot_gallery_condition_scope = mo.ui.dropdown(
        options=_condition_scope_options,
        value=next(iter(_condition_scope_options)),
        label="Condition scope",
        full_width=True,
        disabled=not gallery_catalog,
    )
    plot_gallery_plot_type = mo.ui.dropdown(
        options=_plot_type_options,
        value=next(iter(_plot_type_options)),
        label="Plot type",
        full_width=True,
        disabled=not gallery_catalog,
    )
    plot_gallery_data_display = mo.ui.dropdown(
        options=_data_display_options,
        value=next(iter(_data_display_options)),
        label="Data display",
        full_width=True,
        disabled=not gallery_catalog,
    )
    plot_gallery_axis_scale = mo.ui.dropdown(
        options=_axis_scale_options,
        value=next(iter(_axis_scale_options)),
        label="Y-axis scale",
        full_width=True,
        disabled=not gallery_catalog,
    )
    plot_gallery_normalization = mo.ui.dropdown(
        options=_normalization_options,
        value=next(iter(_normalization_options)),
        label="Temporal normalization",
        full_width=True,
        disabled=not gallery_catalog,
    )
    plot_gallery_build_button = mo.ui.run_button(
        label="Build gallery previews",
        kind="neutral",
        full_width=True,
        disabled=not gallery_catalog,
    )
    return (
        plot_gallery_axis_scale,
        plot_gallery_build_button,
        plot_gallery_condition_scope,
        plot_gallery_data_display,
        plot_gallery_normalization,
        plot_gallery_plot_set,
        plot_gallery_plot_type,
        plot_gallery_search,
    )


@app.cell
def _(
    gallery_catalog,
    plot_gallery_axis_scale,
    plot_gallery_condition_scope,
    plot_gallery_data_display,
    plot_gallery_normalization,
    plot_gallery_plot_set,
    plot_gallery_plot_type,
    plot_gallery_search,
):
    _gallery_query = plot_gallery_search.value.strip().casefold()
    _filters = {
        "plot_set": plot_gallery_plot_set.value,
        "condition_scope": plot_gallery_condition_scope.value,
        "plot_type": plot_gallery_plot_type.value,
        "data_display": plot_gallery_data_display.value,
        "axis_scale": plot_gallery_axis_scale.value,
        "normalization_basis": plot_gallery_normalization.value,
    }
    gallery_filtered_catalog = tuple(
        preview
        for preview in gallery_catalog
        if (not _gallery_query or _gallery_query in preview.search_text)
        and all(
            not expected or getattr(preview, field) == expected
            for field, expected in _filters.items()
        )
    )
    return (gallery_filtered_catalog,)


@app.cell
def _(
    gallery_preview_message,
    list_plot_previews,
    selected_run,
    svg_plot_downloads,
):
    _gallery_preview_update = gallery_preview_message
    gallery_previews = (
        list_plot_previews(selected_run, svg_plot_downloads)
        if selected_run is not None
        else ()
    )
    return (gallery_previews,)


@app.cell
def _(
    gallery_previews,
    plot_gallery_axis_scale,
    plot_gallery_condition_scope,
    plot_gallery_data_display,
    plot_gallery_normalization,
    plot_gallery_plot_set,
    plot_gallery_plot_type,
    plot_gallery_search,
):
    _gallery_query = plot_gallery_search.value.strip().casefold()
    _filters = {
        "plot_set": plot_gallery_plot_set.value,
        "condition_scope": plot_gallery_condition_scope.value,
        "plot_type": plot_gallery_plot_type.value,
        "data_display": plot_gallery_data_display.value,
        "axis_scale": plot_gallery_axis_scale.value,
        "normalization_basis": plot_gallery_normalization.value,
    }
    gallery_filtered_previews = tuple(
        preview
        for preview in gallery_previews
        if (not _gallery_query or _gallery_query in preview.search_text)
        and all(
            not expected or getattr(preview, field) == expected
            for field, expected in _filters.items()
        )
    )
    return (gallery_filtered_previews,)


@app.cell
def _(
    gallery_filtered_catalog,
    plot_gallery_build_button,
    prepare_plot_previews,
    selected_run,
):
    gallery_preview_error = None
    gallery_preview_message = None
    if plot_gallery_build_button.value:
        try:
            if selected_run is None:
                raise ValueError("Select an experiment first.")
            _created_count = prepare_plot_previews(
                selected_run,
                tuple(preview.plot.id for preview in gallery_filtered_catalog),
            )
            gallery_preview_message = (
                f"Prepared {_created_count} disposable PDF-page preview(s) for the shown plots."
                if _created_count
                else "Gallery previews are already current or the shown plots already have SVGs."
            )
        except Exception as exc:
            gallery_preview_error = str(exc)
    return gallery_preview_error, gallery_preview_message


@app.cell
def _(gallery_filtered_previews, generate_plot_svg, mo, selected_run):
    def _download_plot(plot):
        if selected_run is None:
            raise ValueError("Select an experiment first.")
        return generate_plot_svg(selected_run, plot.id).read_bytes()

    gallery_download_buttons = {
        plot.id: mo.download(
            data=lambda plot=plot: _download_plot(plot),
            filename=plot.svg_path.name,
            mimetype="image/svg+xml",
            label="Download SVG",
        )
        for preview in gallery_filtered_previews
        for plot in (preview.plot,)
    }
    return (gallery_download_buttons,)


@app.cell
def _(describe_run_artifacts, selected_run, svg_plot_downloads):
    run_artifact_error = None
    run_artifact_state = None
    if selected_run is not None:
        try:
            run_artifact_state = describe_run_artifacts(
                selected_run,
                plot_count=len(svg_plot_downloads),
            )
        except Exception as exc:
            run_artifact_error = str(exc)
    return run_artifact_error, run_artifact_state


@app.cell
def _(mo, run_artifact_state, svg_plot_downloads):
    _dataset_options = (
        {
            dataset.label: dataset.id
            for dataset in run_artifact_state.datasets
        }
        if run_artifact_state is not None
        else {}
    )
    _artifact_options = (
        {
            artifact.label: artifact.label
            for artifact in run_artifact_state.artifacts
        }
        if run_artifact_state is not None
        else {}
    )
    _plot_options = {plot.label: plot.id for plot in svg_plot_downloads}
    artifact_selector = mo.ui.dropdown(
        options=_artifact_options,
        value=next(iter(_artifact_options), None),
        allow_select_none=True,
        searchable=True,
        label="Run file to open",
        full_width=True,
        disabled=not _artifact_options,
    )
    dataset_selector = mo.ui.dropdown(
        options=_dataset_options,
        value=next(iter(_dataset_options), None),
        allow_select_none=True,
        searchable=True,
        label="Workbook sheet",
        full_width=True,
        disabled=not _dataset_options,
    )
    plot_selector = mo.ui.dropdown(
        options=_plot_options,
        value=next(iter(_plot_options), None),
        allow_select_none=True,
        searchable=True,
        label="Canonical plot",
        full_width=True,
        disabled=not _plot_options,
    )
    open_artifact_button = mo.ui.run_button(
        label="Open selected file",
        kind="neutral",
        disabled=not _artifact_options,
    )
    open_dataset_button = mo.ui.run_button(
        label="Open workbook",
        kind="neutral",
        disabled=not _dataset_options,
    )
    open_plate_setup_button = mo.ui.run_button(
        label="Open plate_setup.xlsx",
        kind="neutral",
        disabled=(
            run_artifact_state is None
            or run_artifact_state.plate_setup is None
        ),
    )
    plot_prepare_button = mo.ui.run_button(
        label="Prepare SVG preview",
        kind="neutral",
        disabled=not _plot_options,
    )
    return (
        artifact_selector,
        dataset_selector,
        open_artifact_button,
        open_dataset_button,
        open_plate_setup_button,
        plot_prepare_button,
        plot_selector,
    )


@app.cell
def _(artifact_selector, dataset_selector, plot_selector, run_artifact_state, svg_plot_downloads):
    selected_artifact = (
        next(
            (
                artifact
                for artifact in run_artifact_state.artifacts
                if artifact.label == artifact_selector.value
            ),
            None,
        )
        if run_artifact_state is not None
        else None
    )
    selected_dataset = (
        next(
            (
                dataset
                for dataset in run_artifact_state.datasets
                if dataset.id == dataset_selector.value
            ),
            None,
        )
        if run_artifact_state is not None
        else None
    )
    selected_svg_plot = next(
        (plot for plot in svg_plot_downloads if plot.id == plot_selector.value),
        None,
    )
    return selected_artifact, selected_dataset, selected_svg_plot


@app.cell
def _(generate_plot_svg, plot_prepare_button, selected_run, selected_svg_plot):
    svg_prepare_error = None
    svg_prepare_message = None
    if plot_prepare_button.value:
        try:
            if selected_run is None or selected_svg_plot is None:
                raise ValueError("Select a canonical plot first.")
            _svg_path = generate_plot_svg(selected_run, selected_svg_plot.id)
            svg_prepare_message = f"Prepared {_svg_path.name} in results/svg/."
        except Exception as exc:
            svg_prepare_error = str(exc)
    return svg_prepare_error, svg_prepare_message


@app.cell
def _(mo, selected_svg_plot, svg_prepare_message):
    _svg_prepare_update = svg_prepare_message
    if selected_svg_plot is not None and selected_svg_plot.svg_path.is_file():
        _svg_path = selected_svg_plot.svg_path
        plot_svg_download = mo.download(
            data=lambda: _svg_path.read_bytes(),
            filename=_svg_path.name,
            mimetype="image/svg+xml",
            label="Download SVG",
        )
        plot_svg_preview = mo.image(_svg_path)
    else:
        plot_svg_download = mo.md("Prepare this graph before downloading its SVG.")
        plot_svg_preview = mo.callout(
            "Select a canonical plot and prepare its SVG preview. This generates only that graph in `results/svg/`.",
            kind="info",
        )
    return plot_svg_download, plot_svg_preview


@app.cell
def _(
    open_artifact_button,
    open_dataset_button,
    open_local_path,
    open_plate_setup_button,
    run_artifact_state,
    selected_artifact,
    selected_dataset,
):
    artifact_open_error = None
    artifact_open_message = None
    try:
        if open_artifact_button.value:
            if selected_artifact is None:
                raise ValueError("Select a run file first.")
            open_local_path(selected_artifact.path)
            artifact_open_message = f"Opened {selected_artifact.label}."
        elif open_dataset_button.value:
            if selected_dataset is None:
                raise ValueError("Select a workbook sheet first.")
            open_local_path(selected_dataset.path)
            artifact_open_message = f"Opened {selected_dataset.path.name}."
        elif open_plate_setup_button.value:
            if run_artifact_state is None:
                raise ValueError("Select an experiment first.")
            _plate_path = run_artifact_state.run.path / "plate_setup.xlsx"
            open_local_path(_plate_path)
            artifact_open_message = "Opened plate_setup.xlsx."
    except Exception as exc:
        artifact_open_error = str(exc)
    return artifact_open_error, artifact_open_message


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
def _(list_plot_recompute_targets, selected_run):
    plot_recompute_targets_error = None
    try:
        plot_recompute_targets = (
            list_plot_recompute_targets(selected_run)
            if selected_run is not None
            else ()
        )
    except Exception as exc:
        plot_recompute_targets_error = str(exc)
        plot_recompute_targets = ()
    return plot_recompute_targets, plot_recompute_targets_error


@app.cell
def _(mo, plot_recompute_targets, selected_run):
    _options = {target.label: target.id for target in plot_recompute_targets}
    plot_recompute_target_selector = mo.ui.dropdown(
        options=_options,
        value=next(iter(_options), None),
        allow_select_none=True,
        searchable=False,
        label="Data-affecting control",
        full_width=True,
        disabled=selected_run is None or not _options,
    )
    return (plot_recompute_target_selector,)


@app.cell
def _(plot_recompute_target_selector, select_plot_recompute_target, selected_run):
    plot_recompute_target = None
    plot_recompute_target_error = None
    if selected_run is not None:
        try:
            plot_recompute_target = select_plot_recompute_target(
                selected_run, plot_recompute_target_selector.value
            )
        except Exception as exc:
            plot_recompute_target_error = str(exc)
    return plot_recompute_target, plot_recompute_target_error


@app.cell
def _(mo, plot_recompute_target, selected_run):
    reload_plot_recompute_button = mo.ui.run_button(
        label="Reload data-affecting parameters",
        kind="neutral",
        disabled=selected_run is None or plot_recompute_target is None,
    )
    return (reload_plot_recompute_button,)


@app.cell
def _(
    get_plot_recompute_params_state,
    plot_recompute_params_yaml,
    plot_recompute_target,
    reload_plot_recompute_button,
    selected_run,
    set_plot_recompute_params_state,
):
    plot_recompute_params_error = None
    plot_recompute_params_state = get_plot_recompute_params_state()
    _key = (
        selected_run.name if selected_run is not None else None,
        plot_recompute_target.id if plot_recompute_target is not None else None,
    )
    if selected_run is None or plot_recompute_target is None:
        plot_recompute_params_state = (*_key, "")
    elif plot_recompute_params_state[:2] != _key or reload_plot_recompute_button.value:
        try:
            plot_recompute_params_state = (*_key, plot_recompute_params_yaml(selected_run, plot_recompute_target))
            set_plot_recompute_params_state(plot_recompute_params_state)
        except Exception as exc:
            plot_recompute_params_error = str(exc)
            plot_recompute_params_state = (*_key, "")
    return plot_recompute_params_error, plot_recompute_params_state


@app.cell
def _(mo, plot_recompute_params_state, plot_recompute_target, selected_run, set_plot_recompute_params_state):
    _key = (
        selected_run.name if selected_run is not None else None,
        plot_recompute_target.id if plot_recompute_target is not None else None,
    )
    plot_recompute_params_editor = mo.ui.code_editor(
        value=plot_recompute_params_state[2],
        language="yaml",
        min_height=320,
        max_height=720,
        show_copy_button=True,
        debounce=500,
        label=(f"Editable {plot_recompute_target.label} parameters" if plot_recompute_target else "Data-affecting parameters"),
        disabled=selected_run is None or plot_recompute_target is None,
        on_change=lambda value: set_plot_recompute_params_state((*_key, value)),
    )
    return (plot_recompute_params_editor,)


@app.cell
def _(build_plot_recompute_draft, plot_recompute_params_editor, plot_recompute_target, selected_run):
    plot_recompute_draft = None
    plot_recompute_draft_error = None
    if selected_run is not None and plot_recompute_target is not None and plot_recompute_params_editor.value.strip():
        try:
            plot_recompute_draft = build_plot_recompute_draft(
                selected_run, plot_recompute_target, plot_recompute_params_editor.value
            )
        except Exception as exc:
            plot_recompute_draft_error = str(exc)
    return plot_recompute_draft, plot_recompute_draft_error


@app.cell
def _(build_selective_pipeline_plan, plot_recompute_target, selected_run):
    plot_recompute_plan = (
        build_selective_pipeline_plan(
            selected_run,
            stage=plot_recompute_target.stage,
            include_downstream=True,
            use_recommendation=False,
        )
        if selected_run is not None and plot_recompute_target is not None
        else None
    )
    return (plot_recompute_plan,)


@app.cell
def _(mo, plot_recompute_draft, plot_recompute_plan, selected_run):
    plot_recompute_confirm = mo.ui.checkbox(
        label="Queue this data-affecting configuration and its required recomputation",
        disabled=(selected_run is None or plot_recompute_draft is None or not plot_recompute_draft.valid),
    )
    return (plot_recompute_confirm,)


@app.cell
def _(mo, plot_recompute_confirm, plot_recompute_draft, plot_recompute_plan, selected_run):
    plot_recompute_queue = mo.ui.run_button(
        label="Queue recomputation → refresh report",
        kind="danger",
        full_width=True,
        disabled=(
            selected_run is None
            or plot_recompute_draft is None
            or not plot_recompute_draft.valid
            or not plot_recompute_draft.changed
            or not plot_recompute_confirm.value
            or plot_recompute_plan is None
            or not plot_recompute_plan.ready
        ),
    )
    return (plot_recompute_queue,)


@app.cell
def _(
    enqueue_pipeline_job,
    notify_long_jobs,
    plot_recompute_draft,
    plot_recompute_plan,
    plot_recompute_queue,
    selected_run,
):
    plot_recompute_error = None
    plot_recompute_job = None
    if plot_recompute_queue.value:
        try:
            if selected_run is None or plot_recompute_draft is None or plot_recompute_plan is None or not plot_recompute_plan.ready:
                raise ValueError("Select a valid data-affecting configuration before queuing.")
            plot_recompute_job = enqueue_pipeline_job(
                selected_run,
                stages=plot_recompute_plan.stages,
                config_text=plot_recompute_draft.config_text,
                notify_when_complete=notify_long_jobs.value,
                change_provenance=plot_recompute_draft.provenance,
            )
        except Exception as exc:
            plot_recompute_error = str(exc)
    return plot_recompute_error, plot_recompute_job


@app.cell
def _(
    mo,
    plot_recompute_draft,
    plot_recompute_draft_error,
    plot_recompute_error,
    plot_recompute_job,
    plot_recompute_params_error,
    plot_recompute_plan,
    plot_recompute_target,
    plot_recompute_target_error,
    plot_recompute_targets_error,
):
    _error = plot_recompute_targets_error or plot_recompute_target_error or plot_recompute_params_error or plot_recompute_draft_error or plot_recompute_error
    if _error:
        plot_recompute_notice = mo.callout(_error, kind="danger")
    elif plot_recompute_target is None:
        plot_recompute_notice = mo.callout("This run has no configured data-affecting plot controls.", kind="info")
    elif plot_recompute_draft is None:
        plot_recompute_notice = mo.callout(plot_recompute_target.description, kind="info")
    elif not plot_recompute_draft.valid:
        plot_recompute_notice = mo.callout("Resolve the displayed master_config.yaml validation errors before queuing.", kind="danger")
    elif plot_recompute_plan is None or not plot_recompute_plan.ready:
        plot_recompute_notice = mo.callout(plot_recompute_plan.reason if plot_recompute_plan else "Pipeline prerequisites are unavailable.", kind="danger")
    elif not plot_recompute_draft.changed:
        plot_recompute_notice = mo.callout("The draft matches the current master configuration.", kind="info")
    else:
        plot_recompute_notice = mo.callout(plot_recompute_target.description, kind="warn")
    plot_recompute_diff = mo.accordion({"Review master_config.yaml difference": mo.plain_text(plot_recompute_draft.diff_text)}, lazy=False) if plot_recompute_draft is not None and plot_recompute_draft.changed else mo.md("")
    plot_recompute_feedback = mo.callout(f"Queued scientific recomputation `{plot_recompute_job.id}`. The attempt record contains its control, stage, and configuration diff." , kind="success") if plot_recompute_job is not None else mo.md("")
    return plot_recompute_diff, plot_recompute_feedback, plot_recompute_notice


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
def _(empty_condition_plan, mo):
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
    get_setup_condition_plan, set_setup_condition_plan = mo.state(
        empty_condition_plan(6)
    )
    return (
        get_setup_checked_fields,
        get_setup_clipboard,
        get_setup_clipboard_feedback,
        get_setup_config_text,
        get_setup_draft,
        get_setup_keyboard_nonce,
        get_setup_plate,
        get_setup_selection,
        get_setup_condition_plan,
        set_setup_checked_fields,
        set_setup_clipboard,
        set_setup_clipboard_feedback,
        set_setup_config_text,
        set_setup_draft,
        set_setup_keyboard_nonce,
        set_setup_plate,
        set_setup_selection,
        set_setup_condition_plan,
    )


@app.cell
def _(get_setup_condition_plan, mo):
    experimental_condition_plan_editor = mo.ui.data_editor(
        data=get_setup_condition_plan(),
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
def _(get_selected_run_name, integrated_setup_mode, run_records, setup_start_view):
    _setup_start_widgets = setup_start_view.build_setup_start_widgets(
        mode=integrated_setup_mode.value,
        run_records=run_records,
        preferred_edit_name=get_selected_run_name(),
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
    normalize_condition_plan,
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

    if normalize_condition_plan(experimental_condition_plan_editor.value):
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
    else:
        condition_plan_downloads = mo.md(
            "Fill at least one condition row to enable Markdown and CSV downloads."
        )
    condition_plan_preview = mo.md(
        condition_plan_table_markdown(
            experimental_condition_plan_editor.value
        )
    )
    return condition_plan_downloads, condition_plan_preview


@app.cell
def _(condition_plan_table_markdown, experimental_condition_plan_editor,
      get_setup_condition_plan, mo, normalize_condition_plan, set_setup_condition_plan):
    from functions.main_hub.condition_planning import condition_plan_editor_rows

    current_plan = normalize_condition_plan(experimental_condition_plan_editor.value)
    saved_plan = normalize_condition_plan(get_setup_condition_plan())
    def save_condition_plan(_):
        set_setup_condition_plan(condition_plan_editor_rows(current_plan))
    condition_plan_save = mo.ui.button(
        label="Save condition plan", on_click=save_condition_plan, disabled=not bool(current_plan))
    condition_plan_reference = (
        mo.vstack([mo.md("### Saved condition plan"),
                   mo.md("Reference for assigning wells. Edit and save it in Conditions; it is written to the experiment record when the setup is saved."),
                   mo.md(condition_plan_table_markdown(saved_plan)).style({"overflow-x": "auto", "max-width": "100%"})], gap=0.5)
        if saved_plan else mo.md("")
    )
    return condition_plan_save, condition_plan_reference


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
    set_setup_condition_plan,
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
        set_setup_condition_plan(setup_initialization_result.condition_plan_rows)
        integrated_initialize_message = setup_initialization_result.message
    return integrated_initialize_error, integrated_initialize_message

@app.cell
def _(get_setup_draft):
    integrated_setup_draft = get_setup_draft()
    return (integrated_setup_draft,)


@app.cell
def _(mo):
    from functions.main_hub import run_rename as run_rename_service
    from functions.main_hub.views import setup_rename as setup_rename_view

    get_rename_feedback, set_rename_feedback = mo.state(None)
    return get_rename_feedback, run_rename_service, set_rename_feedback, setup_rename_view


@app.cell
def _(integrated_setup_draft, setup_rename_view):
    rename_widgets = setup_rename_view.build_rename_widgets(integrated_setup_draft)
    return (rename_widgets,)


@app.cell
def _(integrated_setup_draft, rename_widgets, run_rename_service):
    rename_plan = None
    rename_preview_error = None
    if integrated_setup_draft is not None and integrated_setup_draft.mode == "edit":
        if rename_widgets.name.value.strip() != integrated_setup_draft.experiment_name:
            try:
                rename_plan = run_rename_service.plan_run_rename(
                    integrated_setup_draft.source_path, rename_widgets.name.value,
                )
            except Exception as exc:
                rename_preview_error = str(exc)
    return rename_plan, rename_preview_error


@app.cell
def _(mo, rename_plan, rename_widgets):
    rename_button = mo.ui.run_button(
        label="Rename saved run",
        disabled=(rename_plan is None or not rename_widgets.confirm.value
                  or rename_widgets.original.value.strip() != rename_plan.source.name),
    )
    return (rename_button,)


@app.cell
def _(
    get_run_catalog_revision, rename_button, rename_plan, rename_widgets,
    run_rename_service, set_rename_feedback, set_run_catalog_revision,
    set_selected_run_name, set_setup_checked_fields, set_setup_clipboard_feedback,
    set_setup_condition_plan, set_setup_config_text, set_setup_draft,
    set_setup_plate, set_setup_selection, setup_session,
):
    if rename_button.value and rename_plan is not None:
        try:
            _result = run_rename_service.rename_run(
                rename_plan, confirmed_name=rename_widgets.original.value,
                confirmed=rename_widgets.confirm.value,
            )
        except Exception as exc:
            set_rename_feedback(f"Rename not completed: {exc}")
        else:
            set_selected_run_name(_result.run_path.name)
            set_run_catalog_revision(get_run_catalog_revision() + 1)
            set_rename_feedback(f"Renamed {_result.previous_name} to {_result.run_path.name}. "
                                f"Original metadata backup: {_result.backup_path}")
            _loaded = setup_session.initialize_setup(
                mode="edit", edit_source=str(_result.run_path), proposal=None,
                plate_format=96, plate_count=1, default_plate_type="Luminescence",
            )
            set_setup_config_text(_loaded.config_text)
            set_setup_draft(_loaded.draft)
            set_setup_checked_fields(())
            set_setup_clipboard_feedback(None)
            set_setup_plate(1)
            set_setup_selection(())
            set_setup_condition_plan(_loaded.condition_plan_rows)
    return


@app.cell
def _(
    get_rename_feedback, integrated_setup_draft, rename_button, rename_plan,
    rename_preview_error, rename_widgets, setup_rename_view,
):
    setup_rename_panel = setup_rename_view.render_rename_panel(
        integrated_setup_draft, rename_widgets, rename_button, rename_plan,
        rename_preview_error, get_rename_feedback(),
    )
    return (setup_rename_panel,)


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
    integrated_uncheck_all_button = mo.ui.button(
        label="Uncheck All",
        on_click=lambda _value: set_setup_checked_fields(()),
        disabled=integrated_setup_draft is None,
        full_width=True,
    )
    return integrated_check_all_button, integrated_uncheck_all_button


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
    integrated_save_confirm = _review_widgets.confirm
    return (
        integrated_preview_button,
        integrated_overwrite_name,
        integrated_save_confirm,
    )


@app.cell
def _(setup_review_view):
    integrated_save_button = setup_review_view.build_setup_save_button()
    return (integrated_save_button,)


@app.cell
def _(mo):
    get_setup_save_state, set_setup_save_state = mo.state((0, None, None))
    return get_setup_save_state, set_setup_save_state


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
    config_draft,
    config_preview_editor,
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
    get_setup_save_state,
    set_setup_save_state,
):
    _consumed, integrated_save_error, integrated_save_result = get_setup_save_state()
    _click = integrated_save_button.value
    integrated_save_ran = False
    if _click > _consumed:
        # Consume before validation or disk writes. Refreshes cannot reuse a click.
        set_setup_save_state((_click, None, None))
        integrated_save_error = None
        integrated_save_result = None
        integrated_save_ran = True
        try:
            save_spec = setup_session.prepare_setup_save(
                draft=integrated_setup_draft,
                workbook_preview=integrated_workbook_preview,
                confirmed=integrated_save_confirm.value,
                overwrite_name=integrated_overwrite_name.value,
                edit_config_draft=integrated_edit_config_draft,
                edit_config_text=integrated_edit_config_editor.value,
                new_config_draft=config_draft,
                new_config_text=config_preview_editor.value,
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
        set_setup_save_state((_click, integrated_save_error, integrated_save_result))
    return integrated_save_error, integrated_save_result, integrated_save_ran


@app.cell
def _(
    get_run_catalog_revision,
    integrated_save_result,
    integrated_save_ran,
    set_experiment_tab,
    set_run_catalog_revision,
    set_selected_run_name,
):
    """Hand a successful setup directly to the selected processing workflow."""

    if integrated_save_ran and integrated_save_result is not None:
        set_selected_run_name(integrated_save_result.run_path.name)
        set_run_catalog_revision(get_run_catalog_revision() + 1)
        set_experiment_tab("Process a run")
    return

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
def _(integrated_setup_draft, selected_run):
    from functions.main_hub.controller import EXPERIMENT_ROOT

    config_pending_setup = (
        integrated_setup_draft is not None and integrated_setup_draft.mode == "new"
    )
    config_target = (
        EXPERIMENT_ROOT / integrated_setup_draft.experiment_name
        if config_pending_setup else selected_run.path if selected_run else None
    )
    return config_pending_setup, config_target


@app.cell
def _(
    build_master_config_preview,
    config_analysis_selector,
    config_import_selector,
    config_module_lookup,
    config_plotting_selector,
    config_transform_selector,
    config_target,
    config_pending_setup,
    integrated_setup_draft,
):
    config_preview = None
    config_preview_error = None
    if config_target is not None:
        try:
            config_preview = build_master_config_preview(
                config_target,
                plate_format=(integrated_setup_draft.plate_format
                              if config_pending_setup else None),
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
    config_target,
):
    config_draft = None
    config_draft_error = None
    if config_preview is not None and config_target is not None:
        try:
            config_draft = parse_master_config_draft(
                config_preview_editor.value,
                selections=config_preview.selections,
                expected_data_file=f"{config_target.name}.xlsx",
            )
        except Exception as exc:
            config_draft_error = str(exc)
    return config_draft, config_draft_error


@app.cell
def _(
    config_draft,
    config_pending_setup,
    config_write_button,
    config_write_confirm,
    selected_run,
    write_master_config,
):
    config_write_error = None
    config_write_result = None
    if config_write_button.value:
        try:
            if config_pending_setup:
                raise ValueError("Use Save Experiment Setup to save this draft's YAML.")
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
        label="Export portable HTML report",
        kind="neutral",
        disabled=selected_run is None,
    )
    open_hub_button = mo.ui.run_button(
        label="Open portable HTML report",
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
def _(mo, selected_run):
    interactive_curve_fit_reload_button = mo.ui.run_button(
        label="Reload finalized data",
        kind="neutral",
        disabled=selected_run is None,
    )
    return (interactive_curve_fit_reload_button,)


@app.cell
def _(mo, selected_run):
    interactive_curve_fit_edit_reload = mo.ui.run_button(
        label="Reload saved fits", disabled=selected_run is None,
    )
    return (interactive_curve_fit_edit_reload,)


@app.cell
def _(interactive_curve_fit_edit_reload, list_interactive_fit_records, selected_run):
    _reload = interactive_curve_fit_edit_reload.value
    interactive_curve_fit_edit_records = ()
    interactive_curve_fit_edit_error = None
    if selected_run is not None:
        try:
            interactive_curve_fit_edit_records = list_interactive_fit_records(selected_run.path)
        except (OSError, ValueError) as error:
            interactive_curve_fit_edit_error = str(error)
    return interactive_curve_fit_edit_error, interactive_curve_fit_edit_records


@app.cell
def _(interactive_curve_fit_edit_records, mo):
    interactive_curve_fit_edit_selector = mo.ui.dropdown(
        options={"New fit": None, **{record.title: record.relative_path.as_posix() for record in interactive_curve_fit_edit_records}},
        value="New fit", allow_select_none=False, searchable=True,
        label="Reload IF0X for editing", full_width=True,
    )
    return (interactive_curve_fit_edit_selector,)


@app.cell
def _(interactive_curve_fit_edit_records, interactive_curve_fit_edit_selector, interactive_fit_defaults):
    interactive_curve_fit_edit_record = next(
        (record for record in interactive_curve_fit_edit_records
         if record.relative_path.as_posix() == interactive_curve_fit_edit_selector.value), None,
    )
    interactive_curve_fit_edit_defaults = interactive_fit_defaults(interactive_curve_fit_edit_record)
    return interactive_curve_fit_edit_defaults, interactive_curve_fit_edit_record


@app.cell
def _(interactive_curve_fit_catalog, interactive_curve_fit_edit_record, interactive_fit_reload_notice):
    interactive_curve_fit_edit_notice = interactive_fit_reload_notice(interactive_curve_fit_edit_record, interactive_curve_fit_catalog)
    return (interactive_curve_fit_edit_notice,)


@app.cell
def _(interactive_curve_fit_edit_defaults, mo):
    interactive_curve_fit_x_selector = mo.ui.dropdown(
        options={"Elapsed time": "time", "Parameter 1": "parameter_1_value"},
        value="Parameter 1" if interactive_curve_fit_edit_defaults["x_column"] == "parameter_1_value" else "Elapsed time",
        label="X variable",
        allow_select_none=False,
    )
    return (interactive_curve_fit_x_selector,)


@app.cell
def _(
    CurveFitCatalogError,
    interactive_curve_fit_reload_button,
    interactive_curve_fit_x_selector,
    load_curve_fit_catalog,
    selected_run,
):
    _catalog_reload_request = interactive_curve_fit_reload_button.value
    interactive_curve_fit_catalog = None
    interactive_curve_fit_catalog_error = None
    if selected_run is not None:
        try:
            interactive_curve_fit_catalog = load_curve_fit_catalog(
                selected_run, x_column=interactive_curve_fit_x_selector.value,
            )
        except CurveFitCatalogError as error:
            interactive_curve_fit_catalog_error = str(error)
    return interactive_curve_fit_catalog, interactive_curve_fit_catalog_error


@app.cell
def _(interactive_curve_fit_catalog, interactive_curve_fit_edit_defaults, interactive_curve_fit_edit_record, mo, supported_fit_families):
    _conditions = (
        {
            condition.label: condition.id
            for condition in interactive_curve_fit_catalog.conditions
        }
        if interactive_curve_fit_catalog is not None
        else {}
    )
    _outputs = (
        {
            output.label: output.id
            for output in interactive_curve_fit_catalog.outputs
        }
        if interactive_curve_fit_catalog is not None
        else {}
    )
    _models = {
        family.replace("_", " ").title(): family
        for family in supported_fit_families()
    }
    interactive_curve_fit_condition_selector = mo.ui.dropdown(
        options=_conditions,
        value=(next((label for label, value in _conditions.items() if value == interactive_curve_fit_edit_defaults["condition_id"]), None)
               if interactive_curve_fit_edit_record else next(iter(_conditions), None)),
        allow_select_none=True,
        searchable=True,
        label="Fit series (fixed conditions)",
        full_width=True,
        disabled=not _conditions,
    )
    interactive_curve_fit_output_selector = mo.ui.dropdown(
        options=_outputs,
        value=(next((label for label, value in _outputs.items() if value == interactive_curve_fit_edit_defaults["output_id"]), None)
               if interactive_curve_fit_edit_record else next(iter(_outputs), None)),
        allow_select_none=True,
        searchable=True,
        label="Finalized output column",
        full_width=True,
        disabled=not _outputs,
    )
    interactive_curve_fit_model_selector = mo.ui.dropdown(
        options=_models,
        value=next((label for label, value in _models.items() if value == interactive_curve_fit_edit_defaults["fit_family"]), next(iter(_models), None)),
        allow_select_none=False,
        label="Curve-fit model",
        full_width=True,
        disabled=not _models,
    )
    return (
        interactive_curve_fit_condition_selector,
        interactive_curve_fit_model_selector,
        interactive_curve_fit_output_selector,
    )


@app.cell
def _(
    interactive_curve_fit_catalog,
    interactive_curve_fit_condition_selector,
    interactive_curve_fit_output_selector,
):
    interactive_curve_fit_condition = (
        interactive_curve_fit_catalog.condition(
            interactive_curve_fit_condition_selector.value
        )
        if interactive_curve_fit_catalog is not None
        else None
    )
    interactive_curve_fit_output = (
        interactive_curve_fit_catalog.output(interactive_curve_fit_output_selector.value)
        if interactive_curve_fit_catalog is not None
        else None
    )
    return interactive_curve_fit_condition, interactive_curve_fit_output


@app.cell
def _(
    CurveFitCatalogError,
    interactive_curve_fit_catalog,
    interactive_curve_fit_condition,
    interactive_curve_fit_output,
    load_curve_fit_series,
):
    interactive_curve_fit_series = None
    interactive_curve_fit_series_error = None
    if (
        interactive_curve_fit_catalog is not None
        and interactive_curve_fit_condition is not None
        and interactive_curve_fit_output is not None
    ):
        try:
            interactive_curve_fit_series = load_curve_fit_series(
                interactive_curve_fit_catalog,
                condition_id=interactive_curve_fit_condition.id,
                output_id=interactive_curve_fit_output.id,
            )
        except CurveFitCatalogError as error:
            interactive_curve_fit_series_error = str(error)
    return interactive_curve_fit_series, interactive_curve_fit_series_error


@app.cell
def _(interactive_curve_fit_series, interactive_curve_fit_edit_defaults, mo):
    _bounds = (min(interactive_curve_fit_series.aggregate_timepoints), max(interactive_curve_fit_series.aggregate_timepoints)) if interactive_curve_fit_series and interactive_curve_fit_series.aggregate_timepoints else (0.0, 1.0)
    if (interactive_curve_fit_series is not None
            and interactive_curve_fit_series.condition_id == interactive_curve_fit_edit_defaults["condition_id"]
            and interactive_curve_fit_series.output_id == interactive_curve_fit_edit_defaults["output_id"]
            and interactive_curve_fit_edit_defaults["range"] is not None):
        _bounds = interactive_curve_fit_edit_defaults["range"]
    interactive_curve_fit_range = mo.ui.dictionary({
        "start": mo.ui.number(value=float(_bounds[0]), step=0.001, label="X-range start", disabled=interactive_curve_fit_series is None),
        "end": mo.ui.number(value=float(_bounds[1]), step=0.001, label="X-range end", disabled=interactive_curve_fit_series is None),
    })
    return (interactive_curve_fit_range,)


@app.cell
def _(interactive_curve_fit_condition, interactive_curve_fit_edit_defaults, interactive_curve_fit_output, mo):
    _default_title = interactive_curve_fit_edit_defaults["title"] or (
        f"Fit result — {interactive_curve_fit_condition.label} — {interactive_curve_fit_output.label}"
        if interactive_curve_fit_condition is not None and interactive_curve_fit_output is not None
        else "Fit result"
    )
    interactive_curve_fit_chart_title = mo.ui.text(value=str(_default_title), label="Title", full_width=True)
    interactive_curve_fit_x_axis_label = mo.ui.text(
        value=str(interactive_curve_fit_edit_defaults["x_axis"] or (
            interactive_curve_fit_condition.x_label if interactive_curve_fit_condition is not None else "Elapsed time (h)"
        )), label="X-label", full_width=True,
    )
    interactive_curve_fit_y_axis_label = mo.ui.text(
        value=str(interactive_curve_fit_edit_defaults["y_axis"] or (
            interactive_curve_fit_output.aggregate_column if interactive_curve_fit_output is not None else "Value"
        )), label="Y-label", full_width=True,
    )
    return interactive_curve_fit_chart_title, interactive_curve_fit_x_axis_label, interactive_curve_fit_y_axis_label


@app.cell
def _(
    interactive_curve_fit_condition,
    interactive_curve_fit_output,
    interactive_curve_fit_series,
    interactive_curve_fit_view,
    interactive_curve_fit_range,
    interactive_curve_fit_chart_title,
    interactive_curve_fit_x_axis_label,
    interactive_curve_fit_y_axis_label,
    mo,
):
    interactive_curve_fit_time_series_plot = None
    if (
        interactive_curve_fit_series is not None
        and interactive_curve_fit_condition is not None
        and interactive_curve_fit_output is not None
    ):
        interactive_curve_fit_time_series_plot = mo.ui.plotly(
            interactive_curve_fit_view.build_time_series_figure(
                interactive_curve_fit_series,
                condition=interactive_curve_fit_condition,
                output=interactive_curve_fit_output,
                selected_range=(interactive_curve_fit_range.value["start"], interactive_curve_fit_range.value["end"]),
                title=interactive_curve_fit_chart_title.value,
                x_axis_label=interactive_curve_fit_x_axis_label.value,
                y_axis_label=interactive_curve_fit_y_axis_label.value,
            ),
            config={"displaylogo": False, "responsive": True},
            label="Fit X-range selection",
        )
    return (interactive_curve_fit_time_series_plot,)


@app.cell
def _(
    interactive_curve_fit_series,
    interactive_curve_fit_time_series_plot,
    interactive_curve_fit_range,
    plotly_x_range,
    snap_curve_fit_time_selection,
):
    interactive_curve_fit_selection = (
        snap_curve_fit_time_selection(
            interactive_curve_fit_series,
            plotly_x_range(interactive_curve_fit_time_series_plot.ranges) or
            (interactive_curve_fit_range.value["start"], interactive_curve_fit_range.value["end"]),
        )
        if (
            interactive_curve_fit_series is not None
            and interactive_curve_fit_time_series_plot is not None
        )
        else None
    )
    return (interactive_curve_fit_selection,)


@app.cell
def _(
    curve_fit_catalog_readiness,
    interactive_curve_fit_catalog,
    interactive_curve_fit_condition,
    interactive_curve_fit_model_selector,
    interactive_curve_fit_output,
    interactive_curve_fit_selection,
):
    interactive_curve_fit_readiness = (
        curve_fit_catalog_readiness(
            interactive_curve_fit_catalog,
            condition_id=interactive_curve_fit_condition.id,
            output_id=interactive_curve_fit_output.id,
            fit_family=interactive_curve_fit_model_selector.value,
            timepoints=interactive_curve_fit_selection.timepoints,
        )
        if (
            interactive_curve_fit_catalog is not None
            and interactive_curve_fit_condition is not None
            and interactive_curve_fit_output is not None
            and interactive_curve_fit_selection is not None
        )
        else None
    )
    return (interactive_curve_fit_readiness,)


@app.cell
def _(interactive_curve_fit_edit_defaults, mo):
    interactive_curve_fit_rationale = mo.ui.text_area(
        value=str(interactive_curve_fit_edit_defaults["rationale"]),
        label="Selected-range rationale (optional)",
        placeholder="Why is this X range appropriate for this model?",
        rows=3,
        full_width=True,
    )
    return (interactive_curve_fit_rationale,)


@app.cell
def _(interactive_curve_fit_readiness, mo):
    interactive_curve_fit_calculate_button = mo.ui.run_button(
        label="Calculate fit",
        kind="success",
        full_width=True,
        disabled=(
            interactive_curve_fit_readiness is None
            or not interactive_curve_fit_readiness.compatible
        ),
    )
    return (interactive_curve_fit_calculate_button,)


@app.cell
def _(
    calculate_curve_fit,
    interactive_curve_fit_calculate_button,
    interactive_curve_fit_model_selector,
    interactive_curve_fit_rationale,
    interactive_curve_fit_selection,
    interactive_curve_fit_series,
    interactive_curve_fit_edit_record,
    interactive_curve_fit_catalog,
    restored_fit_computation,
):
    interactive_curve_fit_computation = restored_fit_computation(
        interactive_curve_fit_edit_record, interactive_curve_fit_catalog,
        interactive_curve_fit_series, interactive_curve_fit_selection,
        fit_family=interactive_curve_fit_model_selector.value,
        rationale=interactive_curve_fit_rationale.value,
    )
    if interactive_curve_fit_calculate_button.value:
        if interactive_curve_fit_series is None or interactive_curve_fit_selection is None:
            raise ValueError("Select a compatible series, output, and X range before fitting.")
        interactive_curve_fit_computation = calculate_curve_fit(
            interactive_curve_fit_series,
            interactive_curve_fit_selection,
            fit_family=interactive_curve_fit_model_selector.value,
            rationale=interactive_curve_fit_rationale.value,
        )
    return (interactive_curve_fit_computation,)


@app.cell
def _(interactive_curve_fit_computation, mo):
    interactive_curve_fit_save_confirm = mo.ui.checkbox(
        label="I reviewed this fit and approve saving an immutable analysis record.",
        disabled=(
            interactive_curve_fit_computation is None
            or not interactive_curve_fit_computation.succeeded
        ),
    )
    return (interactive_curve_fit_save_confirm,)


@app.cell
def _(interactive_curve_fit_computation, interactive_curve_fit_edit_record, interactive_curve_fit_save_confirm, mo):
    interactive_curve_fit_save_button = mo.ui.run_button(
        label=(f"Update {interactive_curve_fit_edit_record.id} (new revision)" if interactive_curve_fit_edit_record else "Save approved fit as IF0X"),
        kind="success",
        full_width=True,
        disabled=(
            interactive_curve_fit_computation is None
            or not interactive_curve_fit_computation.succeeded
            or not interactive_curve_fit_save_confirm.value
        ),
    )
    return (interactive_curve_fit_save_button,)


@app.cell
def _(
    InteractiveFitRecordError,
    interactive_curve_fit_catalog,
    interactive_curve_fit_computation,
    interactive_curve_fit_save_button,
    interactive_curve_fit_selection,
    interactive_curve_fit_edit_record,
    interactive_curve_fit_chart_title,
    interactive_curve_fit_x_axis_label,
    interactive_curve_fit_y_axis_label,
    save_interactive_fit_record,
):
    interactive_curve_fit_save_error = None
    interactive_curve_fit_save_result = None
    if interactive_curve_fit_save_button.value:
        if (
            interactive_curve_fit_catalog is None
            or interactive_curve_fit_computation is None
            or interactive_curve_fit_selection is None
        ):
            interactive_curve_fit_save_error = (
                "Calculate a successful fit from a selected finalized-data range before saving."
            )
        else:
            try:
                interactive_curve_fit_save_result = save_interactive_fit_record(
                    interactive_curve_fit_catalog,
                    interactive_curve_fit_computation,
                    interactive_curve_fit_selection,
                    chart_settings={
                        "title": interactive_curve_fit_chart_title.value,
                        "x_axis": interactive_curve_fit_x_axis_label.value,
                        "y_axis": interactive_curve_fit_y_axis_label.value,
                        "legend_location": "best",
                    },
                    update_record=interactive_curve_fit_edit_record,
                )
            except InteractiveFitRecordError as error:
                interactive_curve_fit_save_error = str(error)
    return interactive_curve_fit_save_error, interactive_curve_fit_save_result


@app.cell
def _(
    interactive_curve_fit_save_button,
    list_interactive_fit_records,
    selected_run,
):
    _fit_record_reload = interactive_curve_fit_save_button.value
    interactive_curve_fit_saved_records = ()
    interactive_curve_fit_saved_records_error = None
    if selected_run is not None:
        try:
            interactive_curve_fit_saved_records = list_interactive_fit_records(
                selected_run.path, include_history=True,
            )
        except Exception as error:
            interactive_curve_fit_saved_records_error = str(error)
    return interactive_curve_fit_saved_records, interactive_curve_fit_saved_records_error


@app.cell
def _(interactive_curve_fit_saved_records, mo):
    _fit_record_options = {
        record.title: record.relative_path.as_posix()
        for record in interactive_curve_fit_saved_records
    }
    interactive_curve_fit_export_record = mo.ui.dropdown(
        options=_fit_record_options,
        value=next(iter(_fit_record_options), None),
        allow_select_none=True,
        searchable=True,
        label="Saved interactive fit",
        full_width=True,
        disabled=not _fit_record_options,
    )
    interactive_curve_fit_export_format = mo.ui.radio(
        options={"SVG (.svg)": "svg", "PNG (.png)": "png"},
        value="SVG (.svg)",
        label="Export format",
        inline=True,
        disabled=not _fit_record_options,
    )
    return interactive_curve_fit_export_format, interactive_curve_fit_export_record


@app.cell
def _(
    interactive_curve_fit_export_record,
    interactive_curve_fit_saved_records,
):
    interactive_curve_fit_selected_export_record = next(
        (
            record
            for record in interactive_curve_fit_saved_records
            if record.relative_path.as_posix()
            == interactive_curve_fit_export_record.value
        ),
        None,
    )
    return (interactive_curve_fit_selected_export_record,)


@app.cell
def _(interactive_curve_fit_selected_export_record, mo):
    interactive_curve_fit_export_button = mo.ui.run_button(
        label="Export saved fit",
        kind="neutral",
        full_width=True,
        disabled=interactive_curve_fit_selected_export_record is None,
    )
    return (interactive_curve_fit_export_button,)


@app.cell
def _(
    InteractiveFitEvidenceError,
    export_interactive_fit,
    interactive_curve_fit_export_button,
    interactive_curve_fit_export_format,
    interactive_curve_fit_selected_export_record,
    selected_run,
):
    interactive_curve_fit_export_error = None
    interactive_curve_fit_export_message = None
    if interactive_curve_fit_export_button.value:
        if selected_run is None or interactive_curve_fit_selected_export_record is None:
            interactive_curve_fit_export_error = "Select a saved interactive fit before exporting."
        else:
            try:
                exported_fit = export_interactive_fit(
                    selected_run.path,
                    interactive_curve_fit_selected_export_record,
                    output_format=interactive_curve_fit_export_format.value,
                )
                interactive_curve_fit_export_message = (
                    f"Exported {exported_fit.fit_id} as {exported_fit.relative_path.name}. "
                    "Use Experiment record to promote its verified SVG to F0X evidence."
                )
            except InteractiveFitEvidenceError as error:
                interactive_curve_fit_export_error = str(error)
    return interactive_curve_fit_export_error, interactive_curve_fit_export_message


@app.cell
def _(
    interactive_curve_fit_computation,
    interactive_curve_fit_condition,
    interactive_curve_fit_output,
    interactive_curve_fit_series,
    interactive_curve_fit_view,
    interactive_curve_fit_chart_title,
    interactive_curve_fit_x_axis_label,
    interactive_curve_fit_y_axis_label,
    mo,
):
    interactive_curve_fit_fit_plot = None
    if (
        interactive_curve_fit_computation is not None
        and interactive_curve_fit_computation.succeeded
        and interactive_curve_fit_series is not None
        and interactive_curve_fit_condition is not None
        and interactive_curve_fit_output is not None
    ):
        interactive_curve_fit_fit_plot = mo.ui.plotly(
            interactive_curve_fit_view.build_fitted_time_series_figure(
                interactive_curve_fit_series,
                interactive_curve_fit_computation,
                condition=interactive_curve_fit_condition,
                output=interactive_curve_fit_output,
                title=interactive_curve_fit_chart_title.value,
                x_axis_label=interactive_curve_fit_x_axis_label.value,
                y_axis_label=interactive_curve_fit_y_axis_label.value,
            ),
            config={"displaylogo": False, "responsive": True},
            label="Calculated fit result",
        )
    return (interactive_curve_fit_fit_plot,)


@app.cell
def _(
    interactive_curve_fit_catalog,
    interactive_curve_fit_catalog_error,
    interactive_curve_fit_calculate_button,
    interactive_curve_fit_computation,
    interactive_curve_fit_condition,
    interactive_curve_fit_condition_selector,
    interactive_curve_fit_model_selector,
    interactive_curve_fit_output,
    interactive_curve_fit_output_selector,
    interactive_curve_fit_readiness,
    interactive_curve_fit_rationale,
    interactive_curve_fit_chart_title,
    interactive_curve_fit_x_axis_label,
    interactive_curve_fit_y_axis_label,
    interactive_curve_fit_reload_button,
    interactive_curve_fit_export_button,
    interactive_curve_fit_export_error,
    interactive_curve_fit_export_format,
    interactive_curve_fit_export_message,
    interactive_curve_fit_export_record,
    interactive_curve_fit_save_button,
    interactive_curve_fit_save_confirm,
    interactive_curve_fit_save_error,
    interactive_curve_fit_save_result,
    interactive_curve_fit_saved_records_error,
    interactive_curve_fit_selection,
    interactive_curve_fit_series,
    interactive_curve_fit_series_error,
    interactive_curve_fit_fit_plot,
    interactive_curve_fit_time_series_plot,
    interactive_curve_fit_view,
    interactive_curve_fit_x_selector,
    interactive_curve_fit_edit_selector,
    interactive_curve_fit_edit_reload,
    interactive_curve_fit_edit_notice,
    interactive_curve_fit_edit_error,
    interactive_curve_fit_range,
    interactive_curve_fit_edit_record,
):
    interactive_curve_fit_panel = interactive_curve_fit_view.render_interactive_curve_fit(
        interactive_curve_fit_view.InteractiveCurveFitState(
            catalog=interactive_curve_fit_catalog,
            computation=interactive_curve_fit_computation,
            condition=interactive_curve_fit_condition,
            error=interactive_curve_fit_catalog_error or interactive_curve_fit_series_error,
            output=interactive_curve_fit_output,
            readiness=interactive_curve_fit_readiness,
            selection=interactive_curve_fit_selection,
            series=interactive_curve_fit_series,
            export_error=(
                interactive_curve_fit_saved_records_error
                or interactive_curve_fit_export_error
            ),
            export_message=interactive_curve_fit_export_message,
            save_error=interactive_curve_fit_save_error,
            save_id=(
                f"{interactive_curve_fit_save_result.id} v{interactive_curve_fit_save_result.payload.get('revision', 1)}"
                if interactive_curve_fit_save_result is not None
                else None
            ),
            reload_notice=interactive_curve_fit_edit_error or interactive_curve_fit_edit_notice,
            saved_fit=interactive_curve_fit_edit_record,
        ),
        interactive_curve_fit_view.InteractiveCurveFitControls(
            x_selector=interactive_curve_fit_x_selector,
            saved_fit_selector=interactive_curve_fit_edit_selector,
            reload_saved=interactive_curve_fit_edit_reload,
            range_inputs=interactive_curve_fit_range,
            calculate_fit=interactive_curve_fit_calculate_button,
            condition_selector=interactive_curve_fit_condition_selector,
            model_selector=interactive_curve_fit_model_selector,
            output_selector=interactive_curve_fit_output_selector,
            rationale=interactive_curve_fit_rationale,
            chart_title=interactive_curve_fit_chart_title,
            x_axis_label=interactive_curve_fit_x_axis_label,
            y_axis_label=interactive_curve_fit_y_axis_label,
            export_fit=interactive_curve_fit_export_button,
            export_format=interactive_curve_fit_export_format,
            export_record=interactive_curve_fit_export_record,
            save_confirm=interactive_curve_fit_save_confirm,
            save_fit=interactive_curve_fit_save_button,
            reload=interactive_curve_fit_reload_button,
            fit_plot=interactive_curve_fit_fit_plot,
            time_series_plot=interactive_curve_fit_time_series_plot,
        ),
    )
    return (interactive_curve_fit_panel,)


@app.cell
def _(mo, selected_run):
    plot_editor_reload_button = mo.ui.run_button(
        label="Reload editable plots",
        kind="neutral",
        disabled=selected_run is None,
    )
    return (plot_editor_reload_button,)


@app.cell
def _(
    list_editable_plot_recipes,
    plot_catalog_revision,
    plot_editor_reload_button,
    selected_run,
):
    _editor_reload = plot_editor_reload_button.value
    _catalog_revision = plot_catalog_revision
    editable_plot_recipes = ()
    plot_editor_listing_error = None
    if selected_run is not None:
        try:
            editable_plot_recipes = list_editable_plot_recipes(selected_run)
        except Exception as error:
            plot_editor_listing_error = str(error)
    return editable_plot_recipes, plot_editor_listing_error


@app.cell
def _(editable_plot_recipes, mo):
    plot_editor_options = {
        plot.label: plot.id
        for plot in editable_plot_recipes
    }
    plot_editor_selector = mo.ui.dropdown(
        options=plot_editor_options,
        # Marimo validates the initial dropdown value against the display keys
        # of an options mapping, while ``.value`` resolves to the mapped stable
        # recipe ID used by the selection service below.
        value=next(iter(plot_editor_options), None),
        allow_select_none=True,
        searchable=True,
        label="Canonical plot to edit",
        full_width=True,
        disabled=not plot_editor_options,
    )
    return (plot_editor_selector,)


@app.cell
def _(
    PlotEditorError,
    plot_editor_selector,
    select_editable_plot_recipe,
    selected_run,
):
    selected_editor_base_plot = None
    plot_editor_selection_error = None
    if selected_run is not None:
        try:
            selected_editor_base_plot = select_editable_plot_recipe(
                selected_run,
                plot_editor_selector.value,
            )
        except PlotEditorError as error:
            plot_editor_selection_error = str(error)
    return plot_editor_selection_error, selected_editor_base_plot


@app.cell
def _(PlotEditorError, plot_editor_bar_timepoints, selected_editor_base_plot, selected_run):
    plot_editor_bar_timepoint_options = ()
    plot_editor_bar_timepoint_error = None
    if selected_editor_base_plot is not None and selected_run is not None:
        try:
            plot_editor_bar_timepoint_options = plot_editor_bar_timepoints(
                selected_run, selected_editor_base_plot
            )
        except PlotEditorError as error:
            plot_editor_bar_timepoint_error = str(error)
    return plot_editor_bar_timepoint_error, plot_editor_bar_timepoint_options


@app.cell
def _(
    get_plot_editor_bar_timepoint_state,
    nearest_bar_timepoint,
    plot_editor_bar_timepoint_options,
    plot_editor_default_values,
    plot_editor_recreation_source,
    selected_editor_base_plot,
    plot_editor_restore_revision,
    set_plot_editor_bar_timepoint_state,
):
    plot_editor_bar_timepoint_key = None
    plot_editor_selected_bar_timepoint = None
    if selected_editor_base_plot is not None and plot_editor_bar_timepoint_options:
        plot_editor_bar_timepoint_key = (
            selected_editor_base_plot.id,
            selected_editor_base_plot.index_sha256,
            plot_editor_restore_revision,
            (
                plot_editor_recreation_source.id
                if plot_editor_recreation_source is not None
                else "canonical"
            ),
        )
        _saved_key, _saved_timepoint = get_plot_editor_bar_timepoint_state()
        if _saved_key != plot_editor_bar_timepoint_key:
            _canonical_timepoint = plot_editor_default_values.get("bar_timepoint")
            _saved_timepoint = nearest_bar_timepoint(
                plot_editor_bar_timepoint_options,
                _canonical_timepoint,
            )
            set_plot_editor_bar_timepoint_state(
                (plot_editor_bar_timepoint_key, _saved_timepoint)
            )
        plot_editor_selected_bar_timepoint = nearest_bar_timepoint(
            plot_editor_bar_timepoint_options,
            _saved_timepoint,
        )
    return plot_editor_bar_timepoint_key, plot_editor_selected_bar_timepoint


@app.cell
def _(
    mo,
    nearest_bar_timepoint,
    plot_editor_bar_timepoint_key,
    plot_editor_bar_timepoint_options,
    plot_editor_selected_bar_timepoint,
    set_plot_editor_bar_timepoint_state,
    plot_editor_default_values,
    plot_editor_view,
):
    _options = plot_editor_bar_timepoint_options
    _selected_index = next(
        (
            index
            for index, option in enumerate(_options)
            if option.hours == plot_editor_selected_bar_timepoint
        ),
        0,
    )
    _disabled = not _options
    def _snap_typed_time(value):
        nearest = nearest_bar_timepoint(_options, value)
        if nearest is not None:
            set_plot_editor_bar_timepoint_state((plot_editor_bar_timepoint_key, nearest))

    plot_editor_bar_timepoint_slider = mo.ui.slider(
        start=0,
        stop=max(0, len(_options) - 1),
        step=1,
        value=_selected_index,
        label=(
            f"Bar timepoint: {_options[_selected_index].label}"
            if _options
            else "Bar timepoint"
        ),
        full_width=True,
        disabled=_disabled,
        on_change=(
            lambda value: set_plot_editor_bar_timepoint_state(
                (plot_editor_bar_timepoint_key, _options[int(value)].hours)
            )
            if _options
            else None
        ),
    )
    plot_editor_bar_timepoint_input = plot_editor_view.restorable_number(mo,
        start=_options[0].hours if _options else 0,
        stop=_options[-1].hours if _options else 0,
        step=0.001,
        value=plot_editor_selected_bar_timepoint or 0,
        label="Type time (h); snaps to nearest measured timepoint",
        full_width=True,
        disabled=_disabled,
        on_change=_snap_typed_time if _options else None,
    )
    return plot_editor_bar_timepoint_input, plot_editor_bar_timepoint_slider


@app.cell
def _(selected_editor_base_plot):
    selected_editable_plot = selected_editor_base_plot
    return (selected_editable_plot,)


@app.cell
def _(
    list_plot_editor_recreation_sources,
    selected_editable_plot,
    selected_run,
):
    plot_editor_recreation_sources = ()
    plot_editor_recreation_sources_error = None
    if selected_run is not None and selected_editable_plot is not None:
        try:
            plot_editor_recreation_sources = list_plot_editor_recreation_sources(
                selected_run,
                selected_editable_plot,
            )
        except Exception as error:
            plot_editor_recreation_sources_error = str(error)
    return plot_editor_recreation_sources, plot_editor_recreation_sources_error


@app.cell
def _(mo, plot_editor_recreation_sources):
    plot_editor_recreation_options = {
        source.label: source.id for source in plot_editor_recreation_sources
    }
    plot_editor_recreation_selector = mo.ui.dropdown(
        options=plot_editor_recreation_options,
        value=None,
        allow_select_none=True,
        searchable=True,
        label="Load a saved edit",
        full_width=True,
        disabled=not plot_editor_recreation_options,
    )
    return (plot_editor_recreation_selector,)


@app.cell
def _(
    PlotEditorError,
    plot_editor_recreation_selector,
    plot_editor_recreation_sources,
    select_plot_editor_recreation_source,
):
    plot_editor_recreation_source = None
    plot_editor_recreation_selection_error = None
    try:
        plot_editor_recreation_source = select_plot_editor_recreation_source(
            plot_editor_recreation_sources,
            plot_editor_recreation_selector.value,
        )
    except PlotEditorError as error:
        plot_editor_recreation_selection_error = str(error)
    return plot_editor_recreation_selection_error, plot_editor_recreation_source


@app.cell
def _(
    PlotEditorError,
    plot_editor_fields_from_recreation,
    plot_editor_recreation_source,
    selected_editable_plot,
):
    plot_editor_default_error = None
    plot_editor_initial_values = {}
    if selected_editable_plot is not None:
        try:
            plot_editor_initial_values = plot_editor_fields_from_recreation(
                selected_editable_plot,
                plot_editor_recreation_source,
            )
        except PlotEditorError as error:
            plot_editor_default_error = str(error)
    return plot_editor_default_error, plot_editor_initial_values


@app.cell
def _(mo):
    from functions.main_hub.plot_edit_history import EditHistory
    from functions.main_hub.condition_presets import condition_presets, apply_condition_presets, group_condition_presets, FIELD_LABELS
    get_plot_edit_history, set_plot_edit_history = mo.state(None)
    get_plot_edit_restore, set_plot_edit_restore = mo.state((None, 0, {}))
    get_plot_edit_pending, set_plot_edit_pending = mo.state(None)
    return EditHistory, apply_condition_presets, condition_presets, group_condition_presets, FIELD_LABELS, get_plot_edit_history, get_plot_edit_restore, get_plot_edit_pending, set_plot_edit_history, set_plot_edit_restore, set_plot_edit_pending


@app.cell
def _(mo):
    from copy import deepcopy as copy_edit_values
    from functions.main_hub.plot_edit_changes import describe_changes, reset_section, reset_condition
    get_edit_starting, set_edit_starting = mo.state((None, {}))
    return copy_edit_values, describe_changes, reset_section, reset_condition, get_edit_starting, set_edit_starting


@app.cell
def _(get_edit_starting, set_edit_starting, plot_edit_context, plot_editor_fields, copy_edit_values):
    starting_key, starting_fields = get_edit_starting()
    if starting_key != plot_edit_context:
        starting_fields = copy_edit_values(plot_editor_fields) if plot_edit_context else {}
        set_edit_starting((plot_edit_context, starting_fields))
    plot_editor_starting_fields = starting_fields
    return (plot_editor_starting_fields,)


@app.cell
def _(describe_changes, plot_editor_starting_fields, plot_editor_fields, plot_edit_context):
    plot_editor_changes = describe_changes(plot_editor_starting_fields, plot_editor_fields) if plot_edit_context else ()
    return (plot_editor_changes,)


@app.cell
def _(mo, EditHistory, reset_section, reset_condition, plot_editor_view,
      plot_editor_changes, plot_editor_starting_fields, plot_editor_fields,
      plot_editor_section, plot_editor_inspected_id, plot_edit_context,
      get_plot_edit_pending, get_plot_edit_history, get_plot_edit_restore,
      set_plot_edit_pending, set_plot_edit_history, set_plot_edit_restore):
    def reset_visual_scope(condition=False):
        if plot_edit_context is None or get_plot_edit_pending() is not None:
            return
        values = (reset_condition(plot_editor_starting_fields, plot_editor_fields, plot_editor_inspected_id)
                  if condition else reset_section(plot_editor_starting_fields, plot_editor_fields, plot_editor_section.value))
        if values == plot_editor_fields:
            return
        history = get_plot_edit_history()
        if history is None or history.key != plot_edit_context:
            history = EditHistory.start(plot_edit_context, plot_editor_fields)
        set_plot_edit_pending((plot_edit_context, values))
        set_plot_edit_history(history.record(values))
        set_plot_edit_restore((plot_edit_context, get_plot_edit_restore()[1] + 1, values))
    reset_ready = plot_edit_context is not None and get_plot_edit_pending() is None
    plot_editor_reset_section = mo.ui.button(label="Reset section", disabled=not reset_ready or not any(
        item.section == plot_editor_section.value for item in plot_editor_changes),
        on_click=lambda _: reset_visual_scope())
    condition_reset_values = reset_condition(plot_editor_starting_fields, plot_editor_fields, plot_editor_inspected_id)
    plot_editor_reset_condition = mo.ui.button(label="Reset condition appearance",
        disabled=not reset_ready or condition_reset_values == plot_editor_fields,
        on_click=lambda _: reset_visual_scope(True))
    plot_editor_changes_panel = plot_editor_view.changes_summary(plot_editor_changes)
    return plot_editor_reset_section, plot_editor_reset_condition, plot_editor_changes_panel


@app.cell
def _(selected_editable_plot, selected_run, plot_editor_recreation_source):
    plot_edit_context = (
        (selected_run.name, selected_editable_plot.id, selected_editable_plot.index_sha256,
         plot_editor_recreation_source.id if plot_editor_recreation_source else "canonical")
        if selected_run is not None and selected_editable_plot is not None else None
    )
    return (plot_edit_context,)


@app.cell
def _(get_plot_edit_restore, plot_edit_context, plot_editor_initial_values, set_plot_edit_restore):
    restore_key, restore_revision, restored = get_plot_edit_restore()
    if restore_key is not None and restore_key != plot_edit_context:
        set_plot_edit_restore((None, restore_revision, {}))
    plot_editor_restore_revision = restore_revision if restore_key == plot_edit_context else 0
    plot_editor_default_values = (
        dict(restored) if restore_key == plot_edit_context else dict(plot_editor_initial_values)
    )
    return plot_editor_default_values, plot_editor_restore_revision


@app.cell
def _(EditHistory, get_plot_edit_history, get_plot_edit_pending, plot_edit_context, plot_editor_fields,
      set_plot_edit_history, set_plot_edit_pending):
    if plot_edit_context is None:
        if get_plot_edit_history() is not None:
            set_plot_edit_history(None)
        if get_plot_edit_pending() is not None:
            set_plot_edit_pending(None)
    else:
        _history = get_plot_edit_history()
        pending = get_plot_edit_pending()
        if pending is not None and pending[0] == plot_edit_context:
            if plot_editor_fields == pending[1]:
                set_plot_edit_pending(None)
        else:
            if pending is not None:
                set_plot_edit_pending(None)
            updated = (EditHistory.start(plot_edit_context, plot_editor_fields)
                       if _history is None or _history.key != plot_edit_context else _history.record(plot_editor_fields))
            if updated is not _history:
                set_plot_edit_history(updated)
    return


@app.cell
def _(mo, get_plot_edit_history, get_plot_edit_restore, get_plot_edit_pending, plot_edit_context,
      set_plot_edit_history, set_plot_edit_restore, set_plot_edit_pending):
    _history = get_plot_edit_history()
    ready = _history is not None and _history.key == plot_edit_context and get_plot_edit_pending() is None
    def restore_edit(forward):
        current = get_plot_edit_history()
        if current is None or current.key != plot_edit_context or get_plot_edit_pending() is not None:
            return
        updated = current.step(forward)
        if updated is current:
            return
        set_plot_edit_pending((plot_edit_context, updated.current))
        set_plot_edit_history(updated)
        revision = get_plot_edit_restore()[1] + 1
        set_plot_edit_restore((plot_edit_context, revision, updated.current))
    plot_editor_history_controls = mo.hstack([
        mo.ui.button(label="Undo", disabled=not ready or not _history.undo, on_click=lambda _: restore_edit(False)),
        mo.ui.button(label="Redo", disabled=not ready or not _history.redo, on_click=lambda _: restore_edit(True)),
    ], gap=0.5, justify="start")
    return (plot_editor_history_controls,)


@app.cell
def _(condition_presets, group_condition_presets, selected_editable_plot):
    plot_editor_condition_presets = condition_presets(selected_editable_plot.recipe) if selected_editable_plot else ()
    plot_editor_preset_groups = group_condition_presets(plot_editor_condition_presets)
    return plot_editor_condition_presets, plot_editor_preset_groups


@app.cell
def _(mo, plot_editor_preset_groups, FIELD_LABELS):
    field_options = {FIELD_LABELS[field]: field for field in plot_editor_preset_groups}
    plot_editor_preset_field = mo.ui.dropdown(
        options=field_options, value=next(iter(field_options), None),
        label="Preset metadata field", full_width=True, disabled=not field_options)
    plot_editor_preset_values = mo.ui.dictionary({
        field: mo.ui.multiselect(options={preset.value: preset.id for preset in presets}, value=[],
                                label=f"Condition presets · {FIELD_LABELS[field]}", full_width=True)
        for field, presets in plot_editor_preset_groups.items()})
    return plot_editor_preset_field, plot_editor_preset_values


@app.cell
def _(mo, apply_condition_presets, selected_editable_plot, plot_editor_condition_presets,
      plot_editor_preset_groups, plot_editor_preset_field, plot_editor_preset_values, FIELD_LABELS,
      plot_editor_condition_key, plot_editor_auto_fit_value, set_plot_editor_conditions_state, plot_editor_view):
    selected_presets = [identity for identities in plot_editor_preset_values.value.values() for identity in identities]
    preset_selection = apply_condition_presets(plot_editor_condition_presets, selected_presets,
        [item["id"] for item in selected_editable_plot.recipe["conditions"]] if selected_editable_plot else ())
    def apply_selected_presets(_):
        if preset_selection:
            set_plot_editor_conditions_state((plot_editor_condition_key, preset_selection, plot_editor_auto_fit_value))
    plot_editor_preset_apply = mo.ui.button(label="Apply presets", disabled=not selected_presets or selected_editable_plot is None,
                                          on_click=apply_selected_presets)
    preset_summary = {FIELD_LABELS[field]: [preset.value for preset in presets if preset.id in selected_presets]
                      for field, presets in plot_editor_preset_groups.items() if plot_editor_preset_values.value[field]}
    plot_editor_presets_panel = plot_editor_view.preset_builder(
        plot_editor_preset_field,
        plot_editor_preset_values.elements[plot_editor_preset_field.value] if plot_editor_preset_field.value else mo.md("No metadata presets available."),
        preset_summary, len(preset_selection), plot_editor_preset_apply)
    return (plot_editor_presets_panel,)


@app.cell
def _(
    get_plot_editor_conditions_state,
    plot_editor_conditions,
    plot_editor_default_values,
    plot_editor_recreation_source,
    selected_editable_plot,
    plot_editor_restore_revision,
    set_plot_editor_conditions_state,
):
    plot_editor_available_conditions = ()
    plot_editor_auto_fit_value = False
    plot_editor_condition_selection = ()
    plot_editor_condition_key = None
    if selected_editable_plot is not None:
        plot_editor_available_conditions = plot_editor_conditions(selected_editable_plot)
        plot_editor_condition_key = (
            selected_editable_plot.id,
            selected_editable_plot.index_sha256,
            plot_editor_restore_revision,
            (
                plot_editor_recreation_source.id
                if plot_editor_recreation_source is not None
                else "canonical"
            ),
        )
        _saved_key, _saved_selection, _saved_auto_fit = get_plot_editor_conditions_state()
        _all_condition_ids = tuple(
            condition.id for condition in plot_editor_available_conditions
        )
        if _saved_key != plot_editor_condition_key:
            _requested_ids = tuple(
                str(value)
                for value in plot_editor_default_values.get(
                    "included_conditions",
                    _all_condition_ids,
                )
            )
            _unknown_requested_ids = sorted(
                set(_requested_ids) - set(_all_condition_ids)
            )
            # An incompatible recreation source is blocked before this cell; this
            # fallback also avoids turning a changed condition set into a hidden
            # selection when the current recipe is reloaded.
            if _unknown_requested_ids:
                plot_editor_condition_selection = _all_condition_ids
            else:
                plot_editor_condition_selection = _requested_ids
            plot_editor_auto_fit_value = bool(
                plot_editor_default_values.get("auto_fit_conditions", False)
            )
            set_plot_editor_conditions_state(
                (
                    plot_editor_condition_key,
                    plot_editor_condition_selection,
                    plot_editor_auto_fit_value,
                )
            )
        else:
            _available_ids = set(_all_condition_ids)
            plot_editor_condition_selection = tuple(
                condition_id
                for condition_id in _saved_selection
                if condition_id in _available_ids
            )
            plot_editor_auto_fit_value = bool(_saved_auto_fit)
    return (
        plot_editor_available_conditions,
        plot_editor_auto_fit_value,
        plot_editor_condition_key,
        plot_editor_condition_selection,
    )


@app.cell
def _(
    mo,
    plot_editor_available_conditions,
    plot_editor_auto_fit_value,
    plot_editor_condition_key,
    plot_editor_condition_selection,
    plot_editor_default_values,
    selected_editable_plot,
    set_plot_editor_conditions_state,
):
    _disabled = selected_editable_plot is None or not plot_editor_available_conditions
    _all_condition_ids = tuple(condition.id for condition in plot_editor_available_conditions)
    def _set_condition_included(condition_id, included):
        _selected_ids = set(plot_editor_condition_selection)
        if included:
            _selected_ids.add(condition_id)
        else:
            _selected_ids.discard(condition_id)
        set_plot_editor_conditions_state(
            (
                plot_editor_condition_key,
                tuple(
                    item for item in _all_condition_ids if item in _selected_ids
                ),
                plot_editor_auto_fit_value,
            )
        )

    plot_editor_condition_selection_fields = mo.ui.dictionary(
        {
            condition.id: mo.ui.checkbox(
                value=condition.id in plot_editor_condition_selection,
                label="",
                disabled=_disabled,
                on_change=lambda included, condition_id=condition.id: _set_condition_included(
                    condition_id, bool(included)
                ),
            )
            for condition in plot_editor_available_conditions
        },
        label="Included conditions",
    )
    plot_editor_condition_select_all = mo.ui.button(
        label="Select all",
        kind="neutral",
        disabled=_disabled,
        on_click=lambda _: set_plot_editor_conditions_state(
            (plot_editor_condition_key, _all_condition_ids, plot_editor_auto_fit_value)
        ),
    )
    plot_editor_condition_clear_all = mo.ui.button(
        label="Clear all",
        kind="neutral",
        disabled=_disabled,
        on_click=lambda _: set_plot_editor_conditions_state(
            (plot_editor_condition_key, (), plot_editor_auto_fit_value)
        ),
    )
    plot_editor_auto_fit_conditions = mo.ui.checkbox(
        value=plot_editor_auto_fit_value,
        label="Auto-fit remaining conditions",
        disabled=_disabled,
        on_change=lambda value: set_plot_editor_conditions_state(
            (plot_editor_condition_key, plot_editor_condition_selection, bool(value))
        ),
    )
    return (
        plot_editor_auto_fit_conditions,
        plot_editor_condition_clear_all,
        plot_editor_condition_select_all,
        plot_editor_condition_selection_fields,
    )


@app.cell
def _(mo, plot_editor_default_values, selected_editable_plot, plot_editor_view):
    styles = plot_editor_default_values.get("condition_styles", {})
    line_ids = {item.get("condition_id") or (item["condition_ids"][0]
                if isinstance(item.get("condition_ids"), list) and len(item["condition_ids"]) == 1 else None)
                for item in selected_editable_plot.recipe.get("series", [])
                if item.get("mark") == "line"} if selected_editable_plot else set()
    plot_editor_condition_style_fields = mo.ui.dictionary({
        identity: plot_editor_view.style_controls.condition_style_input(mo, text, has_line=identity in line_ids)
        for identity, text in styles.items()
    }, label="Condition line styles")
    return (plot_editor_condition_style_fields,)


@app.cell
def _(plot_editor_condition_style_fields, plot_editor_view):
    # AnyWidget's initial composite wire value is a model reference. Read each
    # live child explicitly so initial state and later frontend edits agree.
    plot_editor_condition_style_values = plot_editor_view.style_controls.condition_style_texts(
        {identity: {name: field.value for name, field in style.elements.items()}
         for identity, style in plot_editor_condition_style_fields.elements.items()})
    return (plot_editor_condition_style_values,)


@app.cell
def _(mo, plot_editor_default_values, selected_editable_plot):
    from functions.main_hub.plot_recipe_adapter import is_half_value_line

    plot_editor_half_value_available = bool(selected_editable_plot and any(
        is_half_value_line(selected_editable_plot.recipe, item)
        for item in selected_editable_plot.recipe.get("series", [])
    ))
    plot_editor_half_value_line_visible = mo.ui.checkbox(
        value=bool(plot_editor_default_values.get("half_value_line_visible", True)),
        label="Show 0.5 reference line", disabled=not plot_editor_half_value_available)
    return plot_editor_half_value_line_visible, plot_editor_half_value_available


@app.cell
def _(mo, plot_editor_default_values, selected_editable_plot, plot_editor_view):
    plot_editor_standard_error_visible = mo.ui.checkbox(
        value=bool(plot_editor_default_values.get("standard_error_visible", True)),
        label="Show standard error", disabled=selected_editable_plot is None)
    plot_editor_standard_error_colors = mo.ui.dictionary({
        identity: plot_editor_view.style_controls.color_input(mo, color, label="StdE color")
        for identity, color in plot_editor_default_values.get("standard_error_colors", {}).items()
    })
    return plot_editor_standard_error_visible, plot_editor_standard_error_colors


@app.cell
def _(plot_editor_standard_error_colors, plot_editor_view):
    plot_editor_standard_error_color_values = plot_editor_view.style_controls.color_values(
        {identity: field.value for identity, field in plot_editor_standard_error_colors.elements.items()})
    return (plot_editor_standard_error_color_values,)


@app.cell
def _(mo):
    get_plot_inspector, set_plot_inspector = mo.state((None, None))
    get_plot_editor_section, set_plot_editor_section = mo.state("Conditions")
    return get_plot_inspector, set_plot_inspector, get_plot_editor_section, set_plot_editor_section


@app.cell
def _(mo, get_plot_editor_section, set_plot_editor_section):
    plot_editor_section = mo.ui.dropdown(
        options=["Conditions", "Appearance", "Axes", "Title & legend", "Light schedule", "Figure", "Transfer & advanced"],
        value=get_plot_editor_section(), allow_select_none=False, label="Editor section", full_width=True,
        on_change=set_plot_editor_section)
    return (plot_editor_section,)


@app.cell
def _(mo):
    from functions.main_hub.condition_batch import batch_appearance_update, batch_appearance_summary
    get_batch_targets, set_batch_targets = mo.state((None, (), 0))
    get_batch_feedback, set_batch_feedback = mo.state(None)
    get_batch_consumed, set_batch_consumed = mo.state(None)
    return batch_appearance_update, batch_appearance_summary, get_batch_targets, set_batch_targets, get_batch_feedback, set_batch_feedback, get_batch_consumed, set_batch_consumed


@app.cell
def _(get_batch_targets, plot_edit_context):
    batch_target_key, batch_saved_targets, batch_seed_revision = get_batch_targets()
    plot_batch_target_seed = (batch_saved_targets if batch_target_key == plot_edit_context else (), batch_seed_revision)
    return (plot_batch_target_seed,)


@app.cell
def _(mo, plot_batch_target_seed, selected_editable_plot):
    target_options = {item["id"]: item["id"] for item in selected_editable_plot.recipe.get("conditions", [])} if selected_editable_plot else {}
    plot_batch_targets = mo.ui.multiselect(options=target_options, value=list(plot_batch_target_seed[0]),
        label="Conditions to style", full_width=True, disabled=not target_options)
    return (plot_batch_targets,)


@app.cell
def _(plot_batch_targets):
    plot_batch_selected = tuple(plot_batch_targets.value)
    return (plot_batch_selected,)


@app.cell
def _(mo, plot_edit_context, selected_editable_plot, set_batch_targets, plot_editor_condition_selection):
    batch_selection_disabled = selected_editable_plot is None or not selected_editable_plot.recipe.get("conditions")
    plot_batch_selection_actions = mo.vstack([
        mo.ui.button(label="Use displayed conditions", disabled=batch_selection_disabled,
            on_click=lambda _: set_batch_targets(lambda current: (plot_edit_context, tuple(plot_editor_condition_selection), current[2] + 1))),
        mo.ui.button(label="Clear styling selection", disabled=batch_selection_disabled,
            on_click=lambda _: set_batch_targets(lambda current: (plot_edit_context, (), current[2] + 1))),
    ], gap=0.5)
    return (plot_batch_selection_actions,)


@app.cell
def _(mo, selected_editable_plot, plot_editor_view):
    disabled_batch = selected_editable_plot is None or not selected_editable_plot.recipe.get("conditions")
    plot_batch_flags = mo.ui.dictionary({
        name: mo.ui.checkbox(value=False, label=label, disabled=disabled_batch)
        for name, label in (("color", "Change main color"), ("linestyle", "Change line style"),
                            ("marker", "Change marker"), ("standard_error_color", "Change StdE color"))})
    plot_batch_color = plot_editor_view.style_controls.color_input(mo, "#336699", label="Batch main color")
    plot_batch_error_color = plot_editor_view.style_controls.color_input(mo, "#888888", label="Batch StdE color")
    plot_batch_line = mo.ui.dropdown(options=plot_editor_view.style_controls.LINE_CHOICES,
        value="━━ Solid", label="Batch line style", full_width=True, disabled=disabled_batch)
    plot_batch_marker = mo.ui.dropdown(options=plot_editor_view.style_controls.MARKER_CHOICES,
        value="○ Circle", label="Batch marker", full_width=True, disabled=disabled_batch)
    return plot_batch_flags, plot_batch_color, plot_batch_error_color, plot_batch_line, plot_batch_marker


@app.cell
def _(mo, selected_editable_plot):
    plot_batch_apply = mo.ui.button(value=0, on_click=lambda count: count + 1,
        label="Apply batch appearance", disabled=selected_editable_plot is None or not selected_editable_plot.recipe.get("conditions"))
    return (plot_batch_apply,)


@app.cell
def _(PlotEditorError, EditHistory, batch_appearance_update, plot_batch_apply, plot_batch_selected,
      plot_batch_flags, plot_batch_color, plot_batch_error_color, plot_batch_line, plot_batch_marker,
      selected_editable_plot, selected_run, plot_editor_fields, plot_edit_context, preview_plot_editor,
      get_batch_consumed, set_batch_consumed, set_batch_feedback,
      get_plot_edit_pending, get_plot_edit_history, get_plot_edit_restore,
      set_plot_edit_pending, set_plot_edit_history, set_plot_edit_restore):
    batch_event = (plot_edit_context, plot_batch_apply.value)
    plot_batch_applied = bool(batch_event[1]) and get_batch_consumed() != batch_event
    if plot_batch_applied:
        set_batch_consumed(batch_event)
        try:
            if get_plot_edit_pending() is not None:
                raise PlotEditorError("Wait for the previous control update, then Apply again.")
            draft_changes = {"color": plot_batch_color.value["value"], "linestyle": plot_batch_line.value,
                             "marker": plot_batch_marker.value, "standard_error_color": plot_batch_error_color.value["value"]}
            checked_changes = {name: value for name, value in draft_changes.items() if plot_batch_flags.elements[name].value}
            proposal = batch_appearance_update(selected_editable_plot, plot_editor_fields, plot_batch_selected, checked_changes)
            # Validate the entire proposal before changing any controls/history.
            preview_plot_editor(selected_run, selected_editable_plot, proposal.fields)
            if proposal.changed_conditions:
                before = get_plot_edit_history()
                if before is None or before.key != plot_edit_context:
                    before = EditHistory.start(plot_edit_context, plot_editor_fields)
                after = before.record(proposal.fields)
                set_plot_edit_pending((plot_edit_context, proposal.fields))
                set_plot_edit_history(after)
                set_plot_edit_restore((plot_edit_context, get_plot_edit_restore()[1] + 1, proposal.fields))
            batch_message = (f"Updated appearance for {len(proposal.changed_conditions)} of {len(plot_batch_selected)} selected conditions."
                             if proposal.changed_conditions else "The selected conditions already have these settings.")
            if proposal.warnings:
                batch_message += "\n\n" + "\n\n".join(proposal.warnings)
            set_batch_feedback((plot_edit_context, "warn" if proposal.warnings else "success", batch_message))
        except PlotEditorError as error:
            set_batch_feedback((plot_edit_context, "warn", str(error)))
    return (plot_batch_applied,)


@app.cell
def _(mo, plot_editor_view, batch_appearance_summary, plot_batch_targets, plot_batch_selection_actions,
      plot_batch_selected, plot_batch_flags, plot_batch_color, plot_batch_error_color,
      plot_batch_line, plot_batch_marker, plot_batch_apply, get_batch_feedback,
      plot_edit_context, selected_editable_plot, plot_editor_fields):
    batch_summary = batch_appearance_summary(selected_editable_plot, plot_editor_fields, plot_batch_selected) if selected_editable_plot else {}
    batch_feedback = get_batch_feedback()
    plot_batch_panel = plot_editor_view.batch_appearance_panel(
        plot_batch_targets, plot_batch_selection_actions, len(plot_batch_selected), batch_summary,
        plot_batch_flags.elements, plot_batch_flags.value,
        {"color": plot_batch_color, "linestyle": plot_batch_line, "marker": plot_batch_marker,
         "standard_error_color": plot_batch_error_color}, plot_batch_apply,
        mo.callout(batch_feedback[2], kind=batch_feedback[1]) if batch_feedback and batch_feedback[0] == plot_edit_context else mo.md(""))
    return (plot_batch_panel,)


@app.cell
def _(get_plot_inspector, selected_editable_plot, plot_editor_conditions, plot_editor_condition_selection):
    # Navigation is independent of restore revisions and visual edit history.
    plot_editor_inspector_key = (selected_editable_plot.id, selected_editable_plot.index_sha256) if selected_editable_plot else None
    plot_editor_inspector_all_conditions = plot_editor_conditions(selected_editable_plot) if selected_editable_plot else ()
    plot_editor_inspector_conditions = tuple(c for c in plot_editor_inspector_all_conditions if c.id in plot_editor_condition_selection)
    stored_key, stored_id = get_plot_inspector()
    _choices = plot_editor_inspector_conditions
    plot_editor_inspected_id = stored_id if stored_key == plot_editor_inspector_key and any(c.id == stored_id for c in _choices) else (_choices[0].id if _choices else None)
    return plot_editor_inspected_id, plot_editor_inspector_key, plot_editor_inspector_conditions, plot_editor_inspector_all_conditions


@app.cell
def _(mo, set_plot_inspector, set_plot_editor_section, plot_editor_inspector_key,
      plot_editor_inspected_id, plot_editor_inspector_conditions, plot_editor_inspector_all_conditions):
    choices = plot_editor_inspector_conditions
    def inspect_condition(identity):
        set_plot_inspector((plot_editor_inspector_key, identity))
    def open_appearance(identity):
        inspect_condition(identity)
        set_plot_editor_section("Appearance")
    plot_editor_inspector_selector = mo.ui.dropdown(
        options={c.id: c.id for c in choices}, value=plot_editor_inspected_id,
        searchable=True, label="Inspect condition appearance", full_width=True,
        disabled=not choices, on_change=inspect_condition)
    plot_editor_inspect_buttons = {
        c.id: mo.ui.button(label="Edit appearance", disabled=c.id not in {item.id for item in choices},
                           on_click=lambda _, identity=c.id: open_appearance(identity))
        for c in plot_editor_inspector_all_conditions}
    return plot_editor_inspector_selector, plot_editor_inspect_buttons


@app.cell
def _(mo, plot_editor_default_values, selected_editable_plot, plot_editor_view):
    has_data_lines = selected_editable_plot is not None and any(
        item.get("mark") == "line" and item.get("role") != "uncertainty"
        for item in selected_editable_plot.recipe.get("series", []))
    plot_editor_line_width = plot_editor_view.range_controls.slider_number_input(
        mo, plot_editor_default_values.get("line_width"), minimum=0.1, maximum=30, step=0.1,
        label="Line width (pt; blank = original)", fallback=1.5, empty_label="Original widths",
        disabled=not has_data_lines)
    return (plot_editor_line_width,)


@app.cell
def _(plot_editor_line_width, plot_editor_light_schedule_alpha, plot_editor_x_tick_rotation, plot_editor_view):
    plot_editor_line_width_value = plot_editor_view.range_controls.number_value(plot_editor_line_width.value)
    plot_editor_light_alpha_value = plot_editor_view.range_controls.number_value(plot_editor_light_schedule_alpha.value)
    plot_editor_rotation_value = plot_editor_view.range_controls.number_value(plot_editor_x_tick_rotation.value)
    return plot_editor_line_width_value, plot_editor_light_alpha_value, plot_editor_rotation_value


@app.cell
def _(plot_editor_condition_filter_message, selected_editable_plot):
    plot_editor_conditions_message = (
        plot_editor_condition_filter_message(selected_editable_plot)
        if selected_editable_plot is not None
        else None
    )
    return (plot_editor_conditions_message,)


@app.cell
def _(mo, plot_editor_default_values, selected_editable_plot, plot_editor_view):
    axes = selected_editable_plot.recipe.get("axes", {}) if selected_editable_plot else {}
    plot_editor_xlim = plot_editor_view.range_controls.axis_limit_input(
        mo, "X", plot_editor_default_values.get("xlim", "auto"),
        fallback=axes.get("x", {}).get("limits"), disabled=selected_editable_plot is None)
    plot_editor_ylim = plot_editor_view.range_controls.axis_limit_input(
        mo, "Y", plot_editor_default_values.get("ylim", "auto"),
        fallback=axes.get("y", {}).get("limits"), disabled=selected_editable_plot is None)
    plot_editor_light_schedule_intervals = plot_editor_view.range_controls.interval_input(
        mo, plot_editor_default_values.get("light_schedule_intervals", "[[0, 1]]"),
        disabled=selected_editable_plot is None)
    return plot_editor_xlim, plot_editor_ylim, plot_editor_light_schedule_intervals


@app.cell
def _(plot_editor_xlim, plot_editor_ylim, plot_editor_light_schedule_intervals):
    plot_editor_xlim_value = plot_editor_xlim.value["value"]
    plot_editor_ylim_value = plot_editor_ylim.value["value"]
    plot_editor_interval_value = plot_editor_light_schedule_intervals.value["value"]
    return plot_editor_xlim_value, plot_editor_ylim_value, plot_editor_interval_value


@app.cell
def _(mo, plot_editor_default_values, selected_editable_plot, plot_editor_view):
    _defaults = plot_editor_default_values
    _disabled = selected_editable_plot is None
    number = lambda **options: plot_editor_view.restorable_number(mo, **options)
    plot_editor_title = mo.ui.text(
        value=str(_defaults.get("title", "")),
        label="Title",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_xlabel = mo.ui.text(
        value=str(_defaults.get("xlabel", "")),
        label="X label",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_ylabel = mo.ui.text(
        value=str(_defaults.get("ylabel", "")),
        label="Y label",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_xscale = mo.ui.dropdown(
        options=["linear", "log", "symlog", "logit"],
        value=str(_defaults.get("xscale", "linear")),
        label="X scale",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_yscale = mo.ui.dropdown(
        options=["linear", "log", "symlog", "logit"],
        value=str(_defaults.get("yscale", "linear")),
        label="Y scale",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_x_tick_rotation = plot_editor_view.range_controls.slider_number_input(
        mo, _defaults.get("x_tick_rotation", 0), minimum=-360, maximum=360, step=1,
        label="X-label rotation (degrees)", fallback=0,
        disabled=_disabled,
    )
    plot_editor_x_label_fields = mo.ui.multiselect(
        options=["condition", "reporter", "condition_reporter", "parameter_1", "parameter_2"],
        value=[
            field for field, selected in _defaults.get("x_label_fields", {}).items()
            if selected
        ],
        label="Bar x-label fields",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_grid = mo.ui.checkbox(
        value=bool(_defaults.get("grid", False)),
        label="Show grid",
        disabled=_disabled,
    )
    plot_editor_legend_visible = mo.ui.checkbox(
        value=bool(_defaults.get("legend_visible", False)),
        label="Show legend",
        disabled=_disabled,
    )
    plot_editor_legend_title = mo.ui.text(
        value=str(_defaults.get("legend_title", "")),
        label="Legend Title",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_legend_location = mo.ui.dropdown(
        options=[
            "best",
            "upper right",
            "upper left",
            "lower left",
            "lower right",
            "right",
            "center left",
            "center right",
            "lower center",
            "upper center",
            "center",
        ],
        value=str(_defaults.get("legend_location", "best")),
        label="Legend location",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_width = number(
        start=2,
        stop=30,
        step=0.5,
        value=_defaults.get("width_inches", 8),
        label="Width (inches)",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_height = number(
        start=2,
        stop=30,
        step=0.5,
        value=_defaults.get("height_inches", 5),
        label="Height (inches)",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_series = mo.ui.code_editor(
        value=str(_defaults.get("series", "{}")),
        language="json",
        min_height=90,
        max_height=200,
        label="Optional series-style overrides (JSON)",
        disabled=_disabled,
    )
    plot_editor_master_visual_override = mo.ui.code_editor(
        value=str(_defaults.get("master_visual_override", "")),
        language="json",
        min_height=100,
        max_height=180,
        label="Master Visual Override (one-line JSON)",
        disabled=_disabled,
    )
    plot_editor_light_schedule_enabled = mo.ui.checkbox(
        value=bool(_defaults.get("light_schedule_enabled", False)),
        label="Add a light schedule",
        disabled=_disabled,
    )
    plot_editor_light_schedule_start = number(
        value=_defaults.get("light_schedule_start", 0),
        label="Start",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_light_schedule_end = number(
        value=_defaults.get("light_schedule_end", 1),
        label="End",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_light_schedule_light_duration = number(
        start=0.001,
        value=_defaults.get("light_schedule_light_duration", 0.25),
        label="Light duration",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_light_schedule_dark_duration = number(
        start=0.001,
        value=_defaults.get("light_schedule_dark_duration", 0.75),
        label="Dark duration",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_light_schedule_unit = mo.ui.dropdown(
        options=["hours", "minutes"],
        value=str(_defaults.get("light_schedule_unit", "hours")),
        label="Time unit",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_light_schedule_position = mo.ui.dropdown(
        options=["top", "bottom"],
        value=str(_defaults.get("light_schedule_position", "top")),
        label="Position",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_light_schedule_height = number(
        start=0.01,
        stop=1,
        step=0.005,
        # Legacy master configs occasionally stored a display height outside
        # Marimo's valid axis-fraction range. Clamp only the UI seed so the Hub
        # remains openable; any saved override is still adapter-validated.
        value=(None if _defaults.get("light_schedule_height", 0.045) is None
               else min(1.0, max(0.01, _defaults.get("light_schedule_height", 0.045)))),
        label="Height (axis fraction)",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_light_schedule_color = mo.ui.text(
        value=str(_defaults.get("light_schedule_color", "#3B82F6")),
        placeholder="#3B82F6",
        label="Color (hex #RRGGBB)",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_light_schedule_alpha = plot_editor_view.range_controls.slider_number_input(
        mo, _defaults.get("light_schedule_alpha", 0.45), minimum=0, maximum=1, step=0.01,
        label="Opacity", fallback=0.45,
        disabled=_disabled,
    )
    plot_editor_light_schedule_type = mo.ui.dropdown(
        options=["Explicit intervals", "Duty cycle"],
        value=("Explicit intervals" if _defaults.get("light_schedule_type") == "intervals" else "Duty cycle"),
        allow_select_none=False, label="Schedule type", full_width=True, disabled=_disabled)
    return (
        plot_editor_grid,
        plot_editor_height,
        plot_editor_legend_location,
        plot_editor_legend_title,
        plot_editor_legend_visible,
        plot_editor_light_schedule_alpha,
        plot_editor_light_schedule_color,
        plot_editor_light_schedule_dark_duration,
        plot_editor_light_schedule_enabled,
        plot_editor_light_schedule_end,
        plot_editor_light_schedule_height,
        plot_editor_light_schedule_light_duration,
        plot_editor_light_schedule_position,
        plot_editor_light_schedule_start,
        plot_editor_light_schedule_type,
        plot_editor_light_schedule_unit,
        plot_editor_master_visual_override,
        plot_editor_series,
        plot_editor_title,
        plot_editor_width,
        plot_editor_xlabel,
        plot_editor_xscale,
        plot_editor_x_tick_rotation,
        plot_editor_x_label_fields,
        plot_editor_ylabel,
        plot_editor_yscale,
    )


@app.cell
def _(mo, plot_editor_light_schedule_type, plot_editor_light_schedule_enabled,
      plot_editor_light_schedule_unit, plot_editor_light_schedule_intervals,
      plot_editor_light_schedule_start, plot_editor_light_schedule_end,
      plot_editor_light_schedule_light_duration, plot_editor_light_schedule_dark_duration,
      plot_editor_light_schedule_position, plot_editor_light_schedule_height,
      plot_editor_light_schedule_color, plot_editor_light_schedule_alpha):
    schedule_fields = plot_editor_light_schedule_intervals if plot_editor_light_schedule_type.value == "Explicit intervals" else mo.vstack([
        mo.hstack([plot_editor_light_schedule_start, plot_editor_light_schedule_end], widths="equal", wrap=True),
        mo.hstack([plot_editor_light_schedule_light_duration, plot_editor_light_schedule_dark_duration], widths="equal", wrap=True),
    ])
    plot_editor_light_schedule = mo.vstack([
        plot_editor_light_schedule_enabled, plot_editor_light_schedule_type,
        plot_editor_light_schedule_unit,
        mo.md(f"All schedule times below are in **{plot_editor_light_schedule_unit.value}**. Changing the unit keeps the entered numbers."),
        schedule_fields,
        mo.hstack([plot_editor_light_schedule_position, plot_editor_light_schedule_height], widths="equal", wrap=True),
        plot_editor_light_schedule_color, plot_editor_light_schedule_alpha,
    ], gap=0.65)
    return (plot_editor_light_schedule,)


@app.cell
def _(mo, selected_editable_plot):
    plot_editor_pane_split = mo.ui.slider(start=20, stop=80, step=1, value=30,
        label="Conditions editor width (%)", full_width=True, show_value=True,
        disabled=selected_editable_plot is None)
    return (plot_editor_pane_split,)


@app.cell
def _(mo, plot_editor_default_values, selected_editable_plot):
    from functions.main_hub.plot_gradients import GRADIENT_PALETTES

    plot_editor_gradient_enabled = mo.ui.checkbox(
        value=bool(plot_editor_default_values.get("gradient_enabled", False)),
        label="Use Gradient", disabled=selected_editable_plot is None,
    )
    plot_editor_gradient_palette = mo.ui.dropdown(
        options=list(GRADIENT_PALETTES),
        value=plot_editor_default_values.get("gradient_palette", "Blue"),
        allow_select_none=False, label="Gradient palette", full_width=True,
    )
    plot_editor_gradient_parameter = mo.ui.dropdown(
        options={"Parameter 1": "parameter_1", "Parameter 2": "parameter_2", "Original condition order": "order"},
        value={"parameter_1": "Parameter 1", "parameter_2": "Parameter 2", "order": "Original condition order"}.get(
            plot_editor_default_values.get("gradient_parameter", "parameter_1"), "Parameter 1"),
        allow_select_none=False, label="Gradient by", full_width=True)
    plot_editor_control_gradient_mode = mo.ui.dropdown(
        options={"Automatic control gradient": "auto", "Original fixed control colors": "legacy"},
        value="Original fixed control colors" if plot_editor_default_values.get("gradient_control_mode") == "legacy" else "Automatic control gradient",
        label="Control colors", allow_select_none=False, full_width=True)
    plot_editor_gradient_endpoints = mo.ui.dictionary({
        f"{palette}_{endpoint}": mo.ui.text(
            value=str(plot_editor_default_values.get("_history_aux", {}).get("endpoints", {}).get(
                f"{palette}_{endpoint}", plot_editor_default_values.get(f"gradient_{endpoint}", color)
                if palette == plot_editor_default_values.get("gradient_palette", "Blue") else color)),
            label="Light / low-value HEX" if endpoint == "low" else "Dark / high-value HEX", full_width=True,
        )
        for palette, colors in GRADIENT_PALETTES.items()
        for endpoint, color in zip(("low", "high"), colors)
    })
    return plot_editor_gradient_enabled, plot_editor_gradient_palette, plot_editor_gradient_endpoints, plot_editor_gradient_parameter, plot_editor_control_gradient_mode


@app.cell
def _(mo, plot_editor_default_values, selected_editable_plot):
    plot_editor_color_options = mo.ui.dictionary({
        "markers_visible": mo.ui.checkbox(
            value=bool(plot_editor_default_values.get("markers_visible", True)),
            label="Show markers", disabled=selected_editable_plot is None),
        **{
            f"gradient_{key}": mo.ui.text(
                value=str(plot_editor_default_values.get(f"gradient_{key}", fallback)),
                label=label, full_width=True, disabled=selected_editable_plot is None,
            )
            for key, fallback, label in (
                ("negative", "#eaeaea", "Control gradient low HEX / negative legacy"),
                ("positive", "#6f6f6f", "Control gradient high HEX / positive legacy"),
            )
        },
        "point_borders": mo.ui.checkbox(
            value=bool(plot_editor_default_values.get("point_borders", False)),
            label="Black data-point borders", disabled=selected_editable_plot is None,
        ),
    })
    return (plot_editor_color_options,)


@app.cell
def _(mo, selected_editable_plot):
    plot_gradient_apply_button = mo.ui.button(value=0, on_click=lambda count: count + 1,
        label="Apply gradient", disabled=selected_editable_plot is None)
    return (plot_gradient_apply_button,)


@app.cell
def _(mo):
    get_gradient_apply_consumed, set_gradient_apply_consumed = mo.state(None)
    get_gradient_apply_feedback, set_gradient_apply_feedback = mo.state(None)
    return get_gradient_apply_consumed, set_gradient_apply_consumed, get_gradient_apply_feedback, set_gradient_apply_feedback


@app.cell
def _(EditHistory, PlotEditorError, plot_gradient_apply_button, plot_edit_context, plot_editor_fields,
      selected_editable_plot, selected_run, preview_plot_editor, get_plot_edit_pending,
      get_plot_edit_history, get_plot_edit_restore, set_plot_edit_pending, set_plot_edit_history,
      set_plot_edit_restore, get_gradient_apply_consumed, set_gradient_apply_consumed, set_gradient_apply_feedback):
    from functions.main_hub.plot_editor import apply_gradient_to_displayed_conditions
    gradient_event = (plot_edit_context, plot_gradient_apply_button.value)
    plot_gradient_applied = bool(gradient_event[1]) and gradient_event != get_gradient_apply_consumed()
    if plot_gradient_applied:
        set_gradient_apply_consumed(gradient_event)
        try:
            if get_plot_edit_pending() is not None:
                raise PlotEditorError("Wait for the previous update, then apply again.")
            proposed = apply_gradient_to_displayed_conditions(selected_editable_plot, plot_editor_fields)
            preview_plot_editor(selected_run, selected_editable_plot, proposed)
            if proposed != plot_editor_fields:
                history = get_plot_edit_history()
                if history is None or history.key != plot_edit_context:
                    history = EditHistory.start(plot_edit_context, plot_editor_fields)
                set_plot_edit_pending((plot_edit_context, proposed))
                set_plot_edit_history(history.record(proposed))
                set_plot_edit_restore((plot_edit_context, get_plot_edit_restore()[1] + 1, proposed))
            set_gradient_apply_feedback((plot_edit_context, "success", "Gradient applied to displayed conditions. Their individual colors can be edited again."))
        except PlotEditorError as error:
            set_gradient_apply_feedback((plot_edit_context, "warn", str(error)))
    return (plot_gradient_applied,)


@app.cell
def _(mo, plot_editor_gradient_enabled, plot_editor_gradient_palette, plot_editor_gradient_endpoints, plot_editor_color_options, plot_editor_gradient_parameter, plot_editor_control_gradient_mode, plot_gradient_apply_button, get_gradient_apply_feedback, plot_edit_context):
    _gradient_feedback = get_gradient_apply_feedback()
    plot_editor_gradient_panel = mo.vstack([
        plot_editor_gradient_enabled,
        mo.vstack([
            plot_editor_gradient_parameter,
            plot_editor_control_gradient_mode,
            plot_editor_gradient_palette,
            mo.hstack([
                plot_editor_gradient_endpoints.elements[f"{plot_editor_gradient_palette.value}_low"],
                plot_editor_gradient_endpoints.elements[f"{plot_editor_gradient_palette.value}_high"],
            ], widths="equal"),
            mo.md("Controls use their control gradient alongside experimental conditions; when displayed alone they use the selected palette. Missing or nonnumeric values use standard colors. Individual HEX edits override gradients; bar data points stay unchanged."),
            plot_gradient_apply_button,
            mo.md("Apply replaces main-color edits for displayed conditions. Line styles, markers and StdE colors stay unchanged."),
            mo.callout(_gradient_feedback[2], kind=_gradient_feedback[1]) if _gradient_feedback and _gradient_feedback[0] == plot_edit_context else mo.md(""),
        ]) if plot_editor_gradient_enabled.value else mo.md("Standard unique condition colors; individual HEX edits override the cycle. Control HEX fields apply with Gradient on."),
        mo.hstack([
            plot_editor_color_options.elements["gradient_negative"],
            plot_editor_color_options.elements["gradient_positive"],
        ], widths="equal"),
        plot_editor_color_options.elements["markers_visible"],
        plot_editor_color_options.elements["point_borders"],
    ])
    return (plot_editor_gradient_panel,)


@app.cell
def _(
    plot_editor_auto_fit_conditions,
    plot_editor_condition_selection,
    plot_editor_condition_style_values,
    plot_editor_standard_error_visible,
    plot_editor_half_value_line_visible,
    plot_editor_standard_error_color_values,
    plot_editor_line_width_value,
    plot_editor_gradient_enabled,
    plot_editor_gradient_palette,
    plot_editor_gradient_parameter,
    plot_editor_control_gradient_mode,
    plot_editor_gradient_endpoints,
    plot_editor_color_options,
    plot_editor_font_sizes,
    plot_editor_data_values,
    plot_editor_legend_label_fields,
    plot_editor_legend_options,
    plot_editor_default_values,
    plot_editor_grid,
    plot_editor_height,
    plot_editor_legend_location,
    plot_editor_legend_title,
    plot_editor_legend_visible,
    plot_editor_light_alpha_value,
    plot_editor_light_schedule_color,
    plot_editor_light_schedule_dark_duration,
    plot_editor_light_schedule_enabled,
    plot_editor_light_schedule_end,
    plot_editor_light_schedule_height,
    plot_editor_interval_value,
    plot_editor_light_schedule_light_duration,
    plot_editor_light_schedule_position,
    plot_editor_light_schedule_start,
    plot_editor_light_schedule_type,
    plot_editor_light_schedule_unit,
    plot_editor_master_visual_override,
    plot_editor_series,
    plot_editor_title,
    plot_editor_width,
    plot_editor_xlabel,
    plot_editor_xlim_value,
    plot_editor_xscale,
    plot_editor_rotation_value,
    plot_editor_x_label_fields,
    plot_editor_selected_bar_timepoint,
    plot_editor_bar_timepoint_input,
    plot_editor_ylabel,
    plot_editor_ylim_value,
    plot_editor_yscale,
):
    plot_editor_fields = {
        "_history_aux": {"endpoints": plot_editor_gradient_endpoints.value},
        **plot_editor_color_options.value,
        "gradient_enabled": plot_editor_gradient_enabled.value,
        "gradient_palette": plot_editor_gradient_palette.value,
        "gradient_parameter": plot_editor_gradient_parameter.value,
        "gradient_control_mode": plot_editor_control_gradient_mode.value,
        "gradient_low": plot_editor_gradient_endpoints.value[f"{plot_editor_gradient_palette.value}_low"],
        "gradient_high": plot_editor_gradient_endpoints.value[f"{plot_editor_gradient_palette.value}_high"],
        **plot_editor_font_sizes.value,
        "data_values_visible": plot_editor_data_values.value,
        "legend_label_fields": plot_editor_default_values.get("legend_label_fields", {}),
        "legend_identity_fields": {
            field: field in plot_editor_legend_label_fields.value
            for field in plot_editor_legend_options
        },
        "title": plot_editor_title.value,
        "xlabel": plot_editor_xlabel.value,
        "ylabel": plot_editor_ylabel.value,
        "xscale": plot_editor_xscale.value,
        "yscale": plot_editor_yscale.value,
        "xlim": plot_editor_xlim_value,
        "x_tick_rotation": plot_editor_rotation_value,
        "x_label_fields": {
            field: field in plot_editor_x_label_fields.value
            for field in ("condition", "reporter", "condition_reporter", "parameter_1", "parameter_2")
        },
        "bar_timepoint": plot_editor_selected_bar_timepoint,
        "ylim": plot_editor_ylim_value,
        "grid": plot_editor_grid.value,
        "legend_visible": plot_editor_legend_visible.value,
        "legend_title": plot_editor_legend_title.value,
        "legend_location": plot_editor_legend_location.value,
        "light_schedule_enabled": plot_editor_light_schedule_enabled.value,
        "light_schedule_type": (
            "intervals"
            if plot_editor_light_schedule_type.value == "Explicit intervals"
            else "duty_cycle"
        ),
        "light_schedule_unit": plot_editor_light_schedule_unit.value,
        "light_schedule_intervals": plot_editor_interval_value,
        "light_schedule_start": plot_editor_light_schedule_start.value,
        "light_schedule_end": plot_editor_light_schedule_end.value,
        "light_schedule_light_duration": plot_editor_light_schedule_light_duration.value,
        "light_schedule_dark_duration": plot_editor_light_schedule_dark_duration.value,
        "light_schedule_position": plot_editor_light_schedule_position.value,
        "light_schedule_height": plot_editor_light_schedule_height.value,
        "light_schedule_color": plot_editor_light_schedule_color.value,
        "light_schedule_alpha": plot_editor_light_alpha_value,
        "width_inches": plot_editor_width.value,
        "height_inches": plot_editor_height.value,
        "master_visual_override": plot_editor_master_visual_override.value,
        "series": plot_editor_series.value,
        "condition_styles": plot_editor_condition_style_values,
        "_gradient_auto_colors": plot_editor_default_values.get("_gradient_auto_colors", {}),
        "standard_error_visible": plot_editor_standard_error_visible.value,
        "half_value_line_visible": plot_editor_half_value_line_visible.value,
        "standard_error_colors": plot_editor_standard_error_color_values,
        "line_width": plot_editor_line_width_value,
        "included_conditions": plot_editor_condition_selection,
        "auto_fit_conditions": plot_editor_auto_fit_conditions.value,
    }
    return (plot_editor_fields,)


@app.cell
def _(mo):
    get_master_apply_feedback, set_master_apply_feedback = mo.state(None)
    get_master_apply_consumed, set_master_apply_consumed = mo.state(None)
    return get_master_apply_feedback, set_master_apply_feedback, get_master_apply_consumed, set_master_apply_consumed


@app.cell
def _(mo, selected_editable_plot):
    # Do not depend on editor values/history: rebuilding the button during a
    # paste can invalidate a click already sent from the browser.
    plot_editor_master_apply_button = mo.ui.button(
        value=0, on_click=lambda count: count + 1,
        label="Apply visual options", disabled=selected_editable_plot is None)
    return (plot_editor_master_apply_button,)


@app.cell
def _(mo, PlotEditorError, EditHistory, plot_editor_fields, plot_editor_master_visual_override,
      plot_editor_master_apply_button,
      plot_edit_context, selected_editable_plot, selected_run, preview_plot_editor,
      get_plot_edit_history, get_plot_edit_pending, get_plot_edit_restore,
      set_plot_edit_history, set_plot_edit_pending, set_plot_edit_restore,
      set_master_apply_feedback, get_master_apply_consumed, set_master_apply_consumed):
    from functions.main_hub.plot_editor import apply_master_visual_override

    def apply_pasted_visual_options(_):
        if selected_editable_plot is None:
            return
        if get_plot_edit_pending() is not None:
            set_master_apply_feedback((plot_edit_context, "warn", "Wait for the previous control update to finish, then click Apply again."))
            return
        try:
            transfer_warnings = []
            updated_fields = apply_master_visual_override(
                selected_editable_plot, plot_editor_fields, plot_editor_master_visual_override.value,
                warnings=transfer_warnings)
            # Rendering also validates text/math and cache-backed timepoint input
            # before any control or history changes are committed.
            applied_preview = preview_plot_editor(selected_run, selected_editable_plot, updated_fields)
            if "bar_timepoint" in applied_preview.overrides:
                updated_fields["bar_timepoint"] = applied_preview.overrides["bar_timepoint"]
        except PlotEditorError as error:
            set_master_apply_feedback((plot_edit_context, "warn", str(error)))
            return
        current = get_plot_edit_history()
        if current is None or current.key != plot_edit_context:
            current = EditHistory.start(plot_edit_context, plot_editor_fields)
        updated = current.record(updated_fields)
        set_plot_edit_pending((plot_edit_context, updated_fields))
        set_plot_edit_history(updated)
        set_plot_edit_restore((plot_edit_context, get_plot_edit_restore()[1] + 1, updated_fields))
        message = "Applied to editor controls. You can now edit them normally."
        if transfer_warnings:
            message += "\n\n" + "\n\n".join(transfer_warnings)
        set_master_apply_feedback((plot_edit_context, "warn" if transfer_warnings else "success", message))

    event = (plot_edit_context, plot_editor_master_apply_button.value)
    plot_editor_master_apply_ran = bool(event[1]) and get_master_apply_consumed() != event
    if plot_editor_master_apply_ran:
        # Consume before restoring controls: those state changes rerun this cell,
        # but must never apply the same click twice or repeatedly reset history.
        set_master_apply_consumed(event)
        apply_pasted_visual_options(None)
    return (plot_editor_master_apply_ran,)


@app.cell
def _(mo, plot_editor_master_apply_button, get_master_apply_feedback, plot_edit_context):
    feedback = get_master_apply_feedback()
    plot_editor_master_apply_panel = mo.vstack([
        plot_editor_master_apply_button,
        mo.callout(feedback[2], kind=feedback[1])
        if feedback is not None and feedback[0] == plot_edit_context else mo.md(""),
    ], gap=0.5)
    return (plot_editor_master_apply_panel,)


@app.cell
def _(
    condition_style_validation_errors,
    plot_editor_condition_style_values,
    selected_editable_plot,
):
    plot_editor_condition_style_errors = (
        condition_style_validation_errors(
            selected_editable_plot,
            plot_editor_condition_style_values,
        )
        if selected_editable_plot is not None
        else {}
    )
    return (plot_editor_condition_style_errors,)


@app.cell
def _(
    mo,
    plot_editor_available_conditions,
    plot_editor_condition_selection_fields,
    plot_editor_condition_style_errors,
    plot_editor_condition_style_fields,
    plot_editor_condition_style_values,
    plot_editor_standard_error_colors,
    plot_editor_inspected_id,
    plot_editor_inspector_selector,
    plot_editor_inspect_buttons,
    plot_editor_view,
):
    rows = [
        plot_editor_view.condition_list_row(
            plot_editor_condition_selection_fields.elements[condition.id], condition.id,
            plot_editor_inspect_buttons[condition.id],
            plot_editor_condition_style_values.get(condition.id),
            separator=index < len(plot_editor_available_conditions) - 1,
        )
        for index, condition in enumerate(plot_editor_available_conditions)
    ]
    table = mo.vstack(
        [
            mo.hstack(
                [
                    mo.md("**Include**"),
                    mo.md("**Condition**"),
                ],
                widths=[1, 9],
                align="center",
                gap=0.5,
            ),
            *rows,
        ],
        gap=0.35,
    ) if plot_editor_available_conditions else mo.callout(
        "This plot has no filterable experimental conditions.", kind="info"
    )
    plot_editor_condition_table = mo.vstack(
        [
            table,
            mo.callout(
                "Fix the highlighted condition entry. The live preview remains on its last valid state.",
                kind="danger",
            ) if plot_editor_condition_style_errors else mo.md(""),
        ],
        gap=0.5,
    )
    plot_editor_condition_inspector = plot_editor_view.condition_inspector(
        plot_editor_inspector_selector,
        plot_editor_condition_style_fields.elements.get(plot_editor_inspected_id),
        plot_editor_standard_error_colors.elements.get(plot_editor_inspected_id),
        plot_editor_condition_style_errors.get(plot_editor_inspected_id),
        plot_editor_inspected_id,
    )
    return plot_editor_condition_table, plot_editor_condition_inspector


@app.cell
def _(legend_field_options, mo, plot_editor_default_values, selected_editable_plot, plot_editor_view):
    _disabled = selected_editable_plot is None
    plot_editor_legend_options = legend_field_options(selected_editable_plot.recipe if selected_editable_plot else {})
    plot_editor_legend_label_fields = mo.ui.multiselect(
        options=list(plot_editor_legend_options),
        value=[name for name in plot_editor_legend_options if plot_editor_default_values.get("legend_identity_fields", {}).get(name)],
        label="Legend identity fields",
        full_width=True,
        disabled=_disabled,
    )
    plot_editor_font_sizes = mo.ui.dictionary({
        name: plot_editor_view.restorable_number(mo,
            start=1,
            stop=max(200, plot_editor_default_values.get(name, 10) or 10),
            step=0.5,
            value=plot_editor_default_values.get(name, 10),
            label=label,
            full_width=True,
            disabled=_disabled,
        )
        for name, label in (
            ("title_fontsize", "Title font size"),
            ("x_tick_fontsize", "X-tick font size"),
            ("y_tick_fontsize", "Y-tick font size"),
            ("x_label_fontsize", "X-label font size"),
            ("y_label_fontsize", "Y-label font size"),
            ("legend_fontsize", "Legend font size"),
            ("data_value_fontsize", "Data-value font size"),
        )
    })
    plot_editor_data_values = mo.ui.checkbox(
        value=bool(plot_editor_default_values.get("data_values_visible", False)),
        label="Show data values on bars",
        disabled=_disabled,
    )
    return plot_editor_data_values, plot_editor_font_sizes, plot_editor_legend_label_fields, plot_editor_legend_options


@app.cell
def _(
    PlotEditorError,
    get_plot_editor_preview_state,
    nearest_bar_timepoint,
    plot_editor_bar_timepoint_input,
    plot_editor_bar_timepoint_options,
    plot_editor_condition_style_errors,
    plot_editor_fields,
    preview_plot_editor,
    selected_editable_plot,
    selected_run,
    set_plot_editor_preview_state,
):
    plot_editor_preview = None
    plot_editor_preview_error = None
    plot_key = (
        (selected_run.name, selected_editable_plot.id, selected_editable_plot.index_sha256)
        if selected_run is not None and selected_editable_plot is not None
        else None
    )
    cached_key, cached_fields, cached_preview = get_plot_editor_preview_state()
    invalid_bar_timepoint = bool(plot_editor_bar_timepoint_options) and nearest_bar_timepoint(
        plot_editor_bar_timepoint_options, plot_editor_bar_timepoint_input.value
    ) is None
    if plot_editor_condition_style_errors or invalid_bar_timepoint:
        if invalid_bar_timepoint:
            plot_editor_preview_error = "Bar timepoint must be a finite number of hours."
        if cached_key == plot_key:
            plot_editor_preview = cached_preview
    elif selected_editable_plot is not None:
        try:
            plot_editor_preview = preview_plot_editor(
                selected_run,
                selected_editable_plot,
                plot_editor_fields,
            )
            field_signature = repr(plot_editor_fields)
            if (cached_key, cached_fields) != (plot_key, field_signature):
                set_plot_editor_preview_state(
                    (plot_key, field_signature, plot_editor_preview)
                )
        except PlotEditorError as error:
            plot_editor_preview_error = str(error)
            if cached_key == plot_key:
                plot_editor_preview = cached_preview
    return plot_editor_preview, plot_editor_preview_error


@app.cell
def _(mo, plot_editor_condition_style_errors, plot_editor_preview, plot_editor_preview_error, selected_editable_plot):
    plot_editor_save_confirm = mo.ui.checkbox(
        label="Save this visual correction as a new immutable iteration",
        disabled=(
            selected_editable_plot is None
            or plot_editor_preview is None
            or bool(plot_editor_condition_style_errors)
            or bool(plot_editor_preview_error)
        ),
    )
    return (plot_editor_save_confirm,)


@app.cell
def _(
    mo,
    plot_editor_condition_style_errors,
    plot_editor_preview,
    plot_editor_preview_error,
    plot_editor_save_confirm,
    selected_editable_plot,
):
    plot_editor_save_button = mo.ui.run_button(
        label="Save plot iteration",
        kind="success",
        full_width=True,
        disabled=(
            selected_editable_plot is None
            or plot_editor_preview is None
            or bool(plot_editor_condition_style_errors)
            or bool(plot_editor_preview_error)
            or not plot_editor_preview.changed
            or not plot_editor_save_confirm.value
        ),
    )
    return (plot_editor_save_button,)


@app.cell
def _(
    PlotEditorError,
    get_plot_editor_feedback,
    plot_editor_condition_style_errors,
    plot_editor_preview,
    plot_editor_preview_error,
    plot_editor_save_button,
    save_plot_editor_preview,
    selected_editable_plot,
    selected_run,
    set_plot_editor_feedback,
):
    _feedback_key = (
        (selected_run.name, selected_editable_plot.id)
        if selected_run is not None and selected_editable_plot is not None
        else None
    )
    _feedback = get_plot_editor_feedback()
    if _feedback[0] != _feedback_key:
        plot_editor_save_error = None
        plot_editor_save_message = None
        set_plot_editor_feedback((_feedback_key, None, None))
    else:
        plot_editor_save_error = _feedback[1]
        plot_editor_save_message = _feedback[2]
    if plot_editor_save_button.value:
        try:
            if plot_editor_condition_style_errors:
                raise PlotEditorError("Fix the highlighted condition entry before saving.")
            if plot_editor_preview_error:
                raise PlotEditorError("Fix the invalid plot input before saving.")
            if selected_run is None or plot_editor_preview is None:
                raise PlotEditorError("Select a valid plot preview before saving.")
            _saved_iteration = save_plot_editor_preview(
                selected_run,
                plot_editor_preview,
            )
            plot_editor_save_message = (
                f"Saved {_saved_iteration.iteration} for "
                f"{_saved_iteration.identity.plot_key}."
            )
            plot_editor_save_error = None
        except PlotEditorError as error:
            plot_editor_save_error = str(error)
            plot_editor_save_message = None
        set_plot_editor_feedback(
            (_feedback_key, plot_editor_save_error, plot_editor_save_message)
        )
    return plot_editor_save_error, plot_editor_save_message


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
def _(get_plot_versions_state, selected_plot_version, selected_run):
    """Reject a previous run's cached snapshot during a run handoff."""

    plot_version_state = get_plot_versions_state()
    selected_plot_version_is_current = (
        selected_run is not None
        and selected_plot_version is not None
        and plot_version_state[0] == selected_run.name
        and selected_plot_version.run_name == selected_run.name
        and any(
            version.id == selected_plot_version.id
            for version in plot_version_state[2]
        )
    )
    return (selected_plot_version_is_current,)


@app.cell
def _(
    compare_plot_version,
    selected_plot_version,
    selected_plot_version_is_current,
    selected_run,
):
    plot_comparison_error = None
    plot_comparisons = ()
    if selected_plot_version_is_current:
        try:
            plot_comparisons = compare_plot_version(
                selected_run,
                selected_plot_version.id,
            )
        except (FileNotFoundError, ValueError) as error:
            plot_comparison_error = (
                "The selected graph version is no longer available. "
                "Reload the version list and choose another version. "
                f"Details: {error}"
            )
    return plot_comparison_error, plot_comparisons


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
    selected_plot_version_is_current,
    selected_run,
):
    queue_plot_restore_button = mo.ui.run_button(
        label="Queue version restore",
        kind="danger",
        full_width=True,
        disabled=(
            selected_run is None
            or selected_plot_version is None
            or not selected_plot_version_is_current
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
    selected_plot_version_is_current,
    selected_run,
):
    plot_restore_error = None
    plot_restore_job = None
    if queue_plot_restore_button.value:
        try:
            if (
                selected_run is None
                or selected_plot_version is None
                or not selected_plot_version_is_current
            ):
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
                title=f"Exporting {selected_run.name}",
                subtitle="Writing a portable report from persisted artifacts without rerunning analysis.",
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
            open_message = f"Opened portable report {selected_run.hub_path.name}."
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
    condition_plan_reference,
    condition_plan_save,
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
    integrated_uncheck_all_button,
    integrated_well_preset,
    setup_view,
):
    setup_layout_controls = setup_view.SetupLayoutControls(
        condition_plan_editor=experimental_condition_plan_editor,
        condition_plan_downloads=condition_plan_downloads,
        condition_plan_preview=condition_plan_preview,
        condition_plan_reference=condition_plan_reference,
        condition_plan_save=condition_plan_save,
        plate_grid=integrated_plate_grid,
        plate_selector=integrated_plate_selector,
        plate_type=integrated_plate_type,
        apply_plate_type=integrated_plate_type_button,
        new_plate_type=integrated_new_plate_type,
        add_plate=integrated_add_plate_button,
        remove_plate=integrated_remove_plate_button,
        well_preset=integrated_well_preset,
        check_all=integrated_check_all_button,
        uncheck_all=integrated_uncheck_all_button,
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
def _(mo):
    from functions.main_hub.views.setup_stage import SetupStageSelector

    setup_section = mo.ui.anywidget(SetupStageSelector())
    return (setup_section,)


@app.cell
def _(
    config_builder_panel,
    config_builder_state,
    config_pending_setup,
    integrated_save_confirm,
    integrated_overwrite_name,
    setup_identity_state,
    setup_layout_controls,
    setup_layout_state,
    setup_review_controls,
    setup_review_state,
    setup_rename_panel,
    setup_start_controls,
    setup_view,
    setup_section,
):
    integrated_setup_panel = setup_view.render_integrated_setup(
        setup_identity_state,
        setup_start_controls,
        setup_layout_state,
        setup_layout_controls,
        setup_review_state,
        setup_review_controls,
        configuration_panel=config_builder_panel,
        rename_panel=setup_rename_panel,
        section=setup_section,
        configuration_state=config_builder_state,
        confirmed=bool(integrated_save_confirm.value),
        overwrite_name=str(integrated_overwrite_name.value or ""),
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
    config_pending_setup,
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
        pending_setup=config_pending_setup,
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
    config_pending_setup,
    integrated_setup_panel,
    legacy_setup_panel,
    mo,
):
    setup_panel = mo.vstack(
        [
            integrated_setup_panel,
            mo.accordion({"Additional tools": legacy_setup_panel}, lazy=False),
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
def _(describe_experiment_lifecycle, pipeline_plan, selected_run):
    experiment_lifecycle = describe_experiment_lifecycle(
        selected_run,
        pipeline_plan,
    )
    return (experiment_lifecycle,)


@app.cell
def _(experiment_lifecycle, mo):
    lifecycle_open_process = mo.ui.run_button(
        label="Open Process workspace",
        kind="neutral",
        disabled=not experiment_lifecycle.setup_complete,
    )
    lifecycle_open_results = mo.ui.run_button(
        label="Review results in Run Hub",
        kind="success",
        disabled=not experiment_lifecycle.results_available,
    )
    return lifecycle_open_process, lifecycle_open_results


@app.cell
def _(
    HUB_TAB_LABELS,
    HubName,
    lifecycle_open_process,
    lifecycle_open_results,
    set_experiment_tab,
    set_workspace_tab,
):
    if lifecycle_open_process.value:
        set_experiment_tab("Process a run")
    if lifecycle_open_results.value:
        set_workspace_tab(HUB_TAB_LABELS[HubName.RUN])
    return


@app.cell
def _(
    experiment_lifecycle,
    lifecycle_open_process,
    lifecycle_open_results,
    lifecycle_view,
):
    experiment_lifecycle_panel = lifecycle_view.render_experiment_lifecycle(
        experiment_lifecycle,
        lifecycle_view.LifecycleControls(
            open_results=lifecycle_open_results,
            process=lifecycle_open_process,
        ),
    )
    return (experiment_lifecycle_panel,)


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
    gallery_download_buttons,
    gallery_catalog,
    gallery_filtered_previews,
    gallery_preview_error,
    gallery_preview_message,
    mo,
    plot_gallery_axis_scale,
    plot_gallery_build_button,
    plot_gallery_condition_scope,
    plot_gallery_data_display,
    plot_gallery_normalization,
    plot_gallery_plot_set,
    plot_gallery_plot_type,
    plot_gallery_search,
    plot_catalog_reload_button,
    run_artifacts_view,
):
    gallery_feedback = (
        mo.callout(gallery_preview_error, kind="danger")
        if gallery_preview_error
        else mo.callout(gallery_preview_message, kind="success")
        if gallery_preview_message
        else mo.md("")
    )
    plot_gallery_panel = run_artifacts_view.render_plot_gallery(
        gallery_filtered_previews,
        controls=run_artifacts_view.PlotGalleryControls(
            axis_scale=plot_gallery_axis_scale,
            build_previews=plot_gallery_build_button,
            condition_scope=plot_gallery_condition_scope,
            data_display=plot_gallery_data_display,
            normalization_basis=plot_gallery_normalization,
            plot_set=plot_gallery_plot_set,
            plot_type=plot_gallery_plot_type,
            reload=plot_catalog_reload_button,
            search=plot_gallery_search,
        ),
        download_buttons=gallery_download_buttons,
        feedback=gallery_feedback,
        total_count=len(gallery_catalog),
    )
    return (plot_gallery_panel,)


@app.cell
def _(
    artifact_open_error,
    artifact_open_message,
    mo,
    open_artifact_button,
    open_dataset_button,
    open_plate_setup_button,
    plot_prepare_button,
    plot_gallery_panel,
    plot_selector,
    plot_svg_download,
    plot_svg_preview,
    run_artifact_error,
    run_artifact_state,
    run_artifacts_view,
    selected_dataset,
    selected_svg_plot,
    svg_listing_error,
    svg_prepare_error,
    svg_prepare_message,
    artifact_selector,
    dataset_selector,
):
    _feedback = []
    if run_artifact_error:
        _feedback.append(mo.callout(run_artifact_error, kind="danger"))
    if svg_listing_error:
        _feedback.append(mo.callout(svg_listing_error, kind="danger"))
    if svg_prepare_error:
        _feedback.append(mo.callout(svg_prepare_error, kind="danger"))
    elif svg_prepare_message:
        _feedback.append(mo.callout(svg_prepare_message, kind="success"))
    if artifact_open_error:
        _feedback.append(mo.callout(artifact_open_error, kind="danger"))
    elif artifact_open_message:
        _feedback.append(mo.callout(artifact_open_message, kind="success"))
    run_artifacts_panel = run_artifacts_view.render_run_artifacts(
        state=run_artifact_state,
        controls=run_artifacts_view.RunArtifactsControls(
            artifact_selector=artifact_selector,
            dataset_selector=dataset_selector,
            open_artifact=open_artifact_button,
            open_dataset=open_dataset_button,
            open_plate_setup=open_plate_setup_button,
            plot_download=plot_svg_download,
            plot_prepare=plot_prepare_button,
            plot_selector=plot_selector,
        ),
        selected_dataset=selected_dataset,
        selected_plot=selected_svg_plot,
        plot_gallery=plot_gallery_panel,
        plot_preview=plot_svg_preview,
        feedback=mo.vstack(_feedback, gap=0.5) if _feedback else mo.md(""),
    )
    return (run_artifacts_panel,)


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
    plot_comparison_error,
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
            comparison_error=plot_comparison_error,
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
def _(mo):
    get_record_editor_draft, set_record_editor_draft = mo.state((None, {}, {}))
    get_record_save_feedback, set_record_save_feedback = mo.state((None, None, None))
    get_record_saved_revision, set_record_saved_revision = mo.state(0)
    return (
        get_record_editor_draft,
        get_record_save_feedback,
        get_record_saved_revision,
        set_record_editor_draft,
        set_record_save_feedback,
        set_record_saved_revision,
    )


@app.cell
def _(mo):
    record_reload_button = mo.ui.run_button(
        label="Reload record from disk",
        kind="neutral",
    )
    return (record_reload_button,)


@app.cell
def _(
    RecordEditError,
    get_record_saved_revision,
    load_experiment_record,
    record_reload_button,
    selected_run,
):
    record_loaded_revision = get_record_saved_revision()
    record_document = None
    record_load_error = None
    if selected_run is not None:
        try:
            record_document = load_experiment_record(selected_run.path)
        except RecordEditError as error:
            record_load_error = str(error)
    return record_document, record_load_error, record_loaded_revision


@app.cell
def _(
    list_downloaded_svgs,
    list_interactive_fit_svgs,
    list_plot_iteration_svgs,
    record_reload_button,
    selected_run,
):
    _record_svg_reload = record_reload_button.value
    record_svg_sources = ()
    record_iteration_sources = ()
    record_interactive_fit_sources = ()
    record_svg_sources_error = None
    if selected_run is not None:
        try:
            record_svg_sources = list_downloaded_svgs(selected_run.path)
            record_iteration_sources = list_plot_iteration_svgs(selected_run.path)
            record_interactive_fit_sources = list_interactive_fit_svgs(selected_run.path)
        except Exception as error:
            record_svg_sources_error = str(error)
    return (
        record_interactive_fit_sources,
        record_iteration_sources,
        record_svg_sources,
        record_svg_sources_error,
    )


@app.cell
def _(mo):
    get_record_evidence_feedback, set_record_evidence_feedback = mo.state(
        (None, None, None)
    )
    return get_record_evidence_feedback, set_record_evidence_feedback


@app.cell
def _(
    EDITABLE_ENTRY_SECTIONS,
    EDITABLE_TEXT_SECTIONS,
    get_record_editor_draft,
    record_document,
    set_record_editor_draft,
):
    if record_document is None:
        record_draft_key = None
        record_text_drafts = {}
        record_entry_drafts = {}
    else:
        record_draft_key = (
            str(record_document.canonical_note_path),
            record_document.source_sha256,
        )
        record_draft_state = get_record_editor_draft()
        if record_draft_state[0] != record_draft_key:
            record_text_drafts = {
                section.name: section.content
                for section in record_document.sections
                if section.name in EDITABLE_TEXT_SECTIONS
            }
            record_entry_drafts = {
                section.name: record_document.entries_for(section.name)
                for section in record_document.sections
                if section.name in EDITABLE_ENTRY_SECTIONS
            }
            set_record_editor_draft(
                (record_draft_key, record_text_drafts, record_entry_drafts)
            )
        else:
            record_text_drafts = record_draft_state[1]
            record_entry_drafts = record_draft_state[2]
    return record_draft_key, record_entry_drafts, record_text_drafts


@app.cell
def _(EDITABLE_TEXT_SECTIONS, mo, record_document):
    record_narrative_options = {
        section.name: section.name
        for section in (record_document.sections if record_document else ())
        if section.name in EDITABLE_TEXT_SECTIONS
    }
    record_narrative_section = mo.ui.dropdown(
        options=record_narrative_options,
        value=next(iter(record_narrative_options), None),
        allow_select_none=True,
        label="Narrative section",
        full_width=True,
        disabled=not record_narrative_options,
    )
    return (record_narrative_section,)


@app.cell
def _(
    mo,
    record_draft_key,
    record_entry_drafts,
    record_narrative_section,
    record_text_drafts,
    set_record_editor_draft,
):
    record_narrative_name = record_narrative_section.value
    record_narrative_value = record_text_drafts.get(record_narrative_name, "")

    def set_narrative_value(value):
        updated_text = dict(record_text_drafts)
        if record_narrative_name is not None:
            updated_text[record_narrative_name] = value
        set_record_editor_draft(
            (record_draft_key, updated_text, record_entry_drafts)
        )

    record_narrative_editor = mo.ui.text_area(
        value=record_narrative_value,
        rows=16,
        debounce=500,
        label="Editable record prose",
        full_width=True,
        disabled=record_narrative_name is None,
        on_change=set_narrative_value,
    )
    return record_narrative_editor, record_narrative_name


@app.cell
def _(EDITABLE_ENTRY_SECTIONS, mo, record_document):
    _record_entry_section_options = {
        section.name: section.name
        for section in (record_document.sections if record_document else ())
        if section.name in EDITABLE_ENTRY_SECTIONS
    }
    record_entry_section = mo.ui.dropdown(
        options=_record_entry_section_options,
        value=next(iter(_record_entry_section_options), None),
        allow_select_none=True,
        label="Structured section",
        full_width=True,
        disabled=not _record_entry_section_options,
    )
    return (record_entry_section,)


@app.cell
def _(mo, record_entry_drafts, record_entry_section):
    record_entry_section_name = record_entry_section.value
    record_section_entries = record_entry_drafts.get(record_entry_section_name, ())
    _record_entry_id_options = {
        f"{entry.id} — {entry.title}": entry.id
        for entry in record_section_entries
    }
    record_entry_selector = mo.ui.dropdown(
        options=_record_entry_id_options,
        value=next(iter(_record_entry_id_options), None),
        allow_select_none=True,
        label="Entry to edit",
        full_width=True,
        disabled=record_entry_section_name is None or not _record_entry_id_options,
    )
    return (
        record_entry_section_name,
        record_entry_selector,
        record_section_entries,
    )


@app.cell
def _(record_entry_selector, record_section_entries):
    record_selected_entry = next(
        (
            entry
            for entry in record_section_entries
            if entry.id == record_entry_selector.value
        ),
        None,
    )
    return (
        record_selected_entry,
    )


@app.cell
def _(mo, record_document, record_selected_entry):
    if (
        record_selected_entry is None
        or record_selected_entry.section != "Conclusions"
    ):
        record_conclusion_evidence = None
        record_conclusion_evidence_panel = mo.md("")
    elif not record_document.figures:
        record_conclusion_evidence = None
        record_conclusion_evidence_panel = mo.callout(
            "No F0X evidence is available yet. Curate a downloaded SVG below, "
            "then reload the record before linking it to this conclusion.",
            kind="info",
        )
    else:
        _current_evidence = next(
            (
                field.value
                for field in record_selected_entry.fields
                if field.name == "Evidence"
            ),
            "",
        )
        _figure_options = {
            f"{figure.id} — {figure.caption}": figure.id
            for figure in record_document.figures
        }
        # ``mo.ui.multiselect`` receives display-option keys as its initial
        # value, not their mapped FNN values. Ignore stale figure references
        # (for example F01 after its manifest entry was removed) so they do
        # not prevent the record editor or its ancestors from rendering.
        _selected_figures = tuple(
            label
            for label, figure_id in _figure_options.items()
            if figure_id in _current_evidence
        )
        record_conclusion_evidence = mo.ui.multiselect(
            options=_figure_options,
            value=_selected_figures,
            label="Evidence figures for this conclusion",
            full_width=True,
        )
        record_conclusion_evidence_panel = record_conclusion_evidence
    return record_conclusion_evidence, record_conclusion_evidence_panel


@app.cell
def _(mo, record_selected_entry):
    if record_selected_entry is None:
        record_entry_form = None
        record_entry_form_panel = mo.callout(
            "Select an entry, or create one for the selected structured section.",
            kind="info",
        )
    else:
        form_widgets = {
            "entry_id": mo.ui.text(
                value=record_selected_entry.id,
                label="ID",
                full_width=True,
            ),
            "entry_title": mo.ui.text(
                value=record_selected_entry.title,
                label="Title",
                full_width=True,
            ),
            "entry_notes": mo.ui.text_area(
                value=record_selected_entry.notes,
                label="Optional notes",
                full_width=True,
            ),
        }
        field_lines = []
        for index, field in enumerate(record_selected_entry.fields):
            key = f"field_{index}"
            form_widgets[key] = mo.ui.text(
                value=field.value,
                label=(
                    "Evidence details · F0X IDs come from the checklist above"
                    if (
                        record_selected_entry.section == "Conclusions"
                        and field.name == "Evidence"
                    )
                    else field.name
                ),
                full_width=True,
            )
            field_lines.append(f"{{{key}}}")
        form_template = "\n".join(
            ["{entry_id}", "{entry_title}", *field_lines, "{entry_notes}"]
        )
        record_entry_form = mo.md(form_template).batch(**form_widgets).form(
            label="Apply entry changes",
            submit_button_label="Apply entry changes",
        )
        record_entry_form_panel = record_entry_form
    return record_entry_form, record_entry_form_panel


@app.cell
def _(record_entry_form):
    record_entry_form_value = (
        record_entry_form.value if record_entry_form is not None else None
    )
    return (record_entry_form_value,)


@app.cell
def _(
    RecordEntry,
    RecordField,
    merge_conclusion_evidence,
    record_draft_key,
    record_entry_drafts,
    record_entry_form_value,
    record_entry_section_name,
    record_conclusion_evidence,
    record_selected_entry,
    record_text_drafts,
    set_record_editor_draft,
):
    if record_entry_form_value is not None and record_selected_entry is not None:
        updated_entry = RecordEntry(
            id=str(record_entry_form_value["entry_id"]).strip(),
            section=record_entry_section_name,
            title=str(record_entry_form_value["entry_title"]).strip(),
            fields=tuple(
                RecordField(
                    field.name,
                    merge_conclusion_evidence(
                        str(record_entry_form_value[f"field_{index}"]).strip(),
                        tuple(record_conclusion_evidence.value)
                        if record_conclusion_evidence is not None
                        else (),
                    )
                    if (
                        record_entry_section_name == "Conclusions"
                        and field.name == "Evidence"
                    )
                    else str(record_entry_form_value[f"field_{index}"]).strip(),
                )
                for index, field in enumerate(record_selected_entry.fields)
            ),
            notes=str(record_entry_form_value["entry_notes"]).strip(),
        )
        updated_entries = tuple(
            updated_entry if entry.id == record_selected_entry.id else entry
            for entry in record_entry_drafts[record_entry_section_name]
        )
        _record_applied_drafts = dict(record_entry_drafts)
        _record_applied_drafts[record_entry_section_name] = updated_entries
        set_record_editor_draft(
            (record_draft_key, record_text_drafts, _record_applied_drafts)
        )
    return


@app.cell
def _(
    mo,
    record_interactive_fit_sources,
    record_iteration_sources,
    record_svg_sources,
    record_svg_sources_error,
):
    record_svg_options = {
        f"Downloaded SVG · {source.title} · {source.relative_path.as_posix()}": (
            f"svg:{source.relative_path.as_posix()}"
        )
        for source in record_svg_sources
    }
    record_svg_options.update(
        {
            f"Saved iteration · {source.title} · {source.output_stem}/{source.plot_key} "
            f"· {source.baseline_id}": f"iteration:{source.relative_path.as_posix()}"
            for source in record_iteration_sources
        }
    )
    record_svg_options.update(
        {
            f"Interactive fit · {source.title} · {source.relative_path.as_posix()}": (
                f"fit:{source.relative_path.as_posix()}"
            )
            for source in record_interactive_fit_sources
        }
    )
    record_svg_source = mo.ui.dropdown(
        options=record_svg_options,
        value=next(iter(record_svg_options), None),
        allow_select_none=True,
        searchable=True,
        label="Evidence source",
        full_width=True,
        disabled=not record_svg_options,
    )
    record_svg_source_notice = (
        mo.callout(record_svg_sources_error, kind="danger")
        if record_svg_sources_error
        else mo.callout(
            "Download a graph, save an edited plot iteration, or export a saved "
            "interactive fit as SVG; it will appear here as an evidence source.",
            kind="info",
        )
        if not record_svg_options
        else mo.md("")
    )
    return record_svg_options, record_svg_source, record_svg_source_notice


@app.cell
def _(
    mo,
    record_interactive_fit_sources,
    record_iteration_sources,
    record_svg_source,
    record_svg_sources,
):
    record_selected_evidence_source = next(
        (
            source
            for source in record_svg_sources
            if record_svg_source.value == f"svg:{source.relative_path.as_posix()}"
        ),
        None,
    )
    if record_selected_evidence_source is None:
        record_selected_evidence_source = next(
            (
                source
                for source in record_iteration_sources
                if record_svg_source.value == f"iteration:{source.relative_path.as_posix()}"
            ),
            None,
        )
    if record_selected_evidence_source is None:
        record_selected_evidence_source = next(
            (
                source
                for source in record_interactive_fit_sources
                if record_svg_source.value == f"fit:{source.relative_path.as_posix()}"
            ),
            None,
        )
    record_svg_caption = mo.ui.text(
        value=(
            record_selected_evidence_source.title
            if record_selected_evidence_source is not None
            else ""
        ),
        label="F0X caption",
        full_width=True,
        disabled=record_selected_evidence_source is None,
    )
    return record_selected_evidence_source, record_svg_caption


@app.cell
def _(mo, record_document, record_selected_evidence_source):
    record_svg_evidence_add_button = mo.ui.run_button(
        label="Create F0X evidence from selected source",
        kind="neutral",
        disabled=record_document is None or record_selected_evidence_source is None,
    )
    return (record_svg_evidence_add_button,)


@app.cell
def _(
    InteractiveFitSvg,
    ManualEvidenceError,
    PlotIterationSvg,
    get_record_evidence_feedback,
    get_record_saved_revision,
    plan_interactive_fit_evidence,
    plan_manual_svg_evidence,
    plan_plot_iteration_evidence,
    record_document,
    record_selected_evidence_source,
    record_svg_caption,
    record_svg_evidence_add_button,
    selected_run,
    set_record_evidence_feedback,
    set_record_saved_revision,
    write_manual_svg_evidence,
):
    record_evidence_feedback = get_record_evidence_feedback()
    record_evidence_key = (
        str(record_document.canonical_note_path)
        if record_document is not None
        else None
    )
    if record_evidence_feedback[0] != record_evidence_key:
        record_evidence_error = None
        record_evidence_message = None
        set_record_evidence_feedback((record_evidence_key, None, None))
    else:
        record_evidence_error = record_evidence_feedback[1]
        record_evidence_message = record_evidence_feedback[2]
    if (
        record_svg_evidence_add_button.value
        and record_document is not None
        and record_selected_evidence_source is not None
        and selected_run is not None
    ):
        try:
            if isinstance(record_selected_evidence_source, PlotIterationSvg):
                evidence_plan = plan_plot_iteration_evidence(
                    record_document,
                    source_run_path=selected_run.path,
                    source=record_selected_evidence_source,
                    caption=record_svg_caption.value,
                )
            elif isinstance(record_selected_evidence_source, InteractiveFitSvg):
                evidence_plan = plan_interactive_fit_evidence(
                    record_document,
                    source_run_path=selected_run.path,
                    source=record_selected_evidence_source,
                    caption=record_svg_caption.value,
                )
            else:
                evidence_plan = plan_manual_svg_evidence(
                    record_document,
                    source_run_path=selected_run.path,
                    source_relative_path=record_selected_evidence_source.relative_path,
                    caption=record_svg_caption.value,
                )
            snapshot = write_manual_svg_evidence(evidence_plan)
            record_evidence_error = None
            record_evidence_message = (
                f"Created {evidence_plan.figure_id} from {snapshot.name}. "
                "Reloaded evidence is now available to cite in Conclusions."
            )
            set_record_evidence_feedback(
                (record_evidence_key, record_evidence_error, record_evidence_message)
            )
            set_record_saved_revision(get_record_saved_revision() + 1)
        except ManualEvidenceError as error:
            record_evidence_error = str(error)
            record_evidence_message = None
            set_record_evidence_feedback(
                (record_evidence_key, record_evidence_error, record_evidence_message)
            )
    return record_evidence_error, record_evidence_message


@app.cell
def _(mo, record_entry_section_name, record_selected_entry):
    record_entry_add_button = mo.ui.run_button(
        label="Add entry",
        kind="neutral",
        disabled=record_entry_section_name is None,
    )
    record_entry_remove_button = mo.ui.run_button(
        label="Remove selected entry",
        kind="warn",
        disabled=record_selected_entry is None,
    )
    return record_entry_add_button, record_entry_remove_button


@app.cell
def _(
    new_record_entry,
    record_draft_key,
    record_entry_add_button,
    record_entry_drafts,
    record_entry_section_name,
    record_text_drafts,
    set_record_editor_draft,
):
    if record_entry_add_button.value and record_entry_section_name is not None:
        entry_ids = tuple(
            entry.id
            for entries in record_entry_drafts.values()
            for entry in entries
        )
        _record_added_drafts = dict(record_entry_drafts)
        _record_added_drafts[record_entry_section_name] = (
            *record_entry_drafts[record_entry_section_name],
            new_record_entry(record_entry_section_name, entry_ids),
        )
        set_record_editor_draft(
            (record_draft_key, record_text_drafts, _record_added_drafts)
        )
    return


@app.cell
def _(
    record_draft_key,
    record_entry_drafts,
    record_entry_remove_button,
    record_entry_section_name,
    record_selected_entry,
    record_text_drafts,
    set_record_editor_draft,
):
    if (
        record_entry_remove_button.value
        and record_entry_section_name is not None
        and record_selected_entry is not None
    ):
        _record_removed_drafts = dict(record_entry_drafts)
        _record_removed_drafts[record_entry_section_name] = tuple(
            entry
            for entry in record_entry_drafts[record_entry_section_name]
            if entry.id != record_selected_entry.id
        )
        set_record_editor_draft(
            (record_draft_key, record_text_drafts, _record_removed_drafts)
        )
    return


@app.cell
def _(
    RecordEditError,
    RecordUpdate,
    plan_record_update,
    record_document,
    record_entry_drafts,
    record_text_drafts,
):
    record_update_plan = None
    record_plan_error = None
    if record_document is not None:
        text_updates = {
            name: value
            for name, value in record_text_drafts.items()
            if value != record_document.section(name).content
        }
        entry_updates = {
            name: tuple(entries)
            for name, entries in record_entry_drafts.items()
            if tuple(entries) != record_document.entries_for(name)
        }
        try:
            record_update_plan = plan_record_update(
                record_document,
                RecordUpdate(
                    text_by_section=text_updates,
                    entries_by_section=entry_updates,
                ),
            )
        except RecordEditError as error:
            record_plan_error = str(error)
    return record_plan_error, record_update_plan


@app.cell
def _(mo, record_update_plan):
    record_save_confirm = mo.ui.checkbox(
        label=(
            "I reviewed the proposed Markdown diff and want to save this "
            "canonical experiment record."
        ),
        disabled=(
            record_update_plan is None
            or not record_update_plan.changed
            or not record_update_plan.valid
        ),
    )
    return (record_save_confirm,)


@app.cell
def _(mo, record_plan_error, record_save_confirm, record_update_plan):
    record_save_button = mo.ui.run_button(
        label="Save validated experiment record",
        kind="success",
        full_width=True,
        disabled=(
            record_plan_error is not None
            or record_update_plan is None
            or not record_update_plan.changed
            or not record_update_plan.valid
            or not record_save_confirm.value
        ),
    )
    return (record_save_button,)


@app.cell
def _(
    RecordEditError,
    get_record_save_feedback,
    get_record_saved_revision,
    record_document,
    record_save_button,
    record_update_plan,
    set_record_save_feedback,
    set_record_saved_revision,
    write_record_update,
):
    record_feedback = get_record_save_feedback()
    record_path_key = (
        str(record_document.canonical_note_path)
        if record_document is not None
        else None
    )
    if record_feedback[0] != record_path_key:
        record_save_error = None
        record_save_message = None
        set_record_save_feedback((record_path_key, None, None))
    else:
        record_save_error = record_feedback[1]
        record_save_message = record_feedback[2]
    if record_save_button.value and record_update_plan is not None:
        try:
            saved_path = write_record_update(record_update_plan)
            record_save_message = (
                f"Saved canonical record: {saved_path}" if saved_path else "No changes to save."
            )
            record_save_error = None
            set_record_save_feedback(
                (record_path_key, record_save_error, record_save_message)
            )
            set_record_saved_revision(get_record_saved_revision() + 1)
        except RecordEditError as error:
            record_save_error = str(error)
            record_save_message = None
            set_record_save_feedback(
                (record_path_key, record_save_error, record_save_message)
            )
    return record_save_error, record_save_message


@app.cell
def _(
    mo,
    record_conclusion_evidence_panel,
    record_entry_add_button,
    record_entry_form_panel,
    record_entry_remove_button,
    record_entry_section,
    record_entry_selector,
    record_load_error,
    record_narrative_editor,
    record_narrative_section,
    record_plan_error,
    record_reload_button,
    record_save_button,
    record_save_confirm,
    record_save_error,
    record_save_message,
    record_update_plan,
    record_document,
    record_editor_view,
    record_evidence_error,
    record_evidence_message,
    record_svg_caption,
    record_svg_evidence_add_button,
    record_svg_source,
    record_svg_source_notice,
):
    record_editor_panel = record_editor_view.render_record_editor(
        record_editor_view.RecordEditorState(
            error=record_load_error,
            evidence_error=record_evidence_error,
            evidence_message=record_evidence_message,
            plan_error=record_plan_error,
            record=record_document,
            plan=record_update_plan,
            save_error=record_save_error,
            save_message=record_save_message,
        ),
        record_editor_view.RecordEditorControls(
            conclusion_evidence=record_conclusion_evidence_panel,
            evidence_add=record_svg_evidence_add_button,
            evidence_caption=record_svg_caption,
            evidence_source=mo.vstack([record_svg_source_notice, record_svg_source]),
            entry_add=record_entry_add_button,
            entry_form=record_entry_form_panel,
            entry_remove=record_entry_remove_button,
            entry_section=record_entry_section,
            entry_selector=record_entry_selector,
            narrative_editor=record_narrative_editor,
            narrative_section=record_narrative_section,
            reload=record_reload_button,
            save=record_save_button,
            save_confirm=record_save_confirm,
        ),
    )
    return (record_editor_panel,)


@app.cell
def _(
    notify_long_jobs,
    plot_recompute_confirm,
    plot_recompute_diff,
    plot_recompute_feedback,
    plot_recompute_notice,
    plot_recompute_params_editor,
    plot_recompute_queue,
    plot_recompute_target_selector,
    reload_plot_recompute_button,
    results_view,
):
    plot_recompute_panel = results_view.render_plot_recompute(
        target_selector=plot_recompute_target_selector,
        reload=reload_plot_recompute_button,
        editor=plot_recompute_params_editor,
        notice=plot_recompute_notice,
        diff=plot_recompute_diff,
        notify_long_jobs=notify_long_jobs,
        confirm=plot_recompute_confirm,
        queue=plot_recompute_queue,
        feedback=plot_recompute_feedback,
    )
    return (plot_recompute_panel,)


@app.cell
def _(
    editable_plot_recipes,
    plot_editor_auto_fit_conditions,
    plot_editor_bar_timepoint_error,
    plot_editor_bar_timepoint_input,
    plot_editor_bar_timepoint_slider,
    plot_editor_condition_clear_all,
    plot_editor_condition_select_all,
    plot_editor_condition_table,
    plot_editor_condition_inspector,
    plot_batch_panel,
    plot_editor_section,
    plot_editor_changes,
    plot_editor_reset_section,
    plot_editor_reset_condition,
    plot_editor_changes_panel,
    plot_editor_history_controls,
    plot_editor_presets_panel,
    plot_editor_standard_error_visible,
    plot_editor_half_value_line_visible,
    plot_editor_half_value_available,
    plot_editor_line_width,
    plot_editor_gradient_panel,
    plot_editor_conditions_message,
    plot_editor_default_error,
    plot_editor_grid,
    plot_editor_height,
    plot_editor_legend_location,
    plot_editor_legend_title,
    plot_editor_legend_visible,
    plot_editor_light_schedule,
    plot_editor_master_visual_override,
    plot_editor_master_apply_panel,
    plot_editor_pane_split,
    plot_editor_listing_error,
    plot_editor_preview,
    plot_editor_preview_error,
    plot_editor_recreation_selection_error,
    plot_editor_recreation_selector,
    plot_editor_recreation_source,
    plot_editor_recreation_sources_error,
    plot_editor_reload_button,
    plot_editor_save_button,
    plot_editor_save_confirm,
    plot_editor_save_error,
    plot_editor_save_message,
    plot_editor_selection_error,
    plot_editor_selector,
    plot_editor_series,
    plot_editor_title,
    plot_editor_view,
    plot_editor_font_sizes,
    plot_editor_data_values,
    plot_editor_legend_label_fields,
    plot_editor_width,
    plot_editor_xlabel,
    plot_editor_xlim,
    plot_editor_xscale,
    plot_editor_x_tick_rotation,
    plot_editor_x_label_fields,
    plot_editor_ylabel,
    plot_editor_ylim,
    plot_editor_yscale,
    selected_editable_plot,
):
    plot_editor_error = (
        plot_editor_listing_error
        or plot_editor_selection_error
        or plot_editor_bar_timepoint_error
        or plot_editor_default_error
        or plot_editor_recreation_selection_error
        or plot_editor_recreation_sources_error
    )
    plot_editor_panel = plot_editor_view.render_plot_editor(
        plot_editor_view.PlotEditorState(
            condition_filter_message=plot_editor_conditions_message,
            error=plot_editor_error,
            input_warning=plot_editor_preview_error,
            plot=selected_editable_plot,
            plot_count=len(editable_plot_recipes),
            preview=plot_editor_preview,
            recreation_error=(
                plot_editor_recreation_source.reuse_error
                if plot_editor_recreation_source is not None
                else None
            ),
            recreation_source=plot_editor_recreation_source,
            save_error=plot_editor_save_error,
            save_message=plot_editor_save_message,
        ),
        plot_editor_view.PlotEditorControls(
            history=plot_editor_history_controls,
            condition_presets=plot_editor_presets_panel,
            standard_error_visible=plot_editor_standard_error_visible,
            half_value_line_visible=plot_editor_half_value_line_visible if plot_editor_half_value_available else None,
            line_width=plot_editor_line_width,
            auto_fit_conditions=plot_editor_auto_fit_conditions,
            bar_timepoint_input=plot_editor_bar_timepoint_input,
            bar_timepoint_slider=plot_editor_bar_timepoint_slider,
            condition_clear_all=plot_editor_condition_clear_all,
            condition_select_all=plot_editor_condition_select_all,
            condition_table=plot_editor_condition_table,
            condition_inspector=plot_editor_condition_inspector,
            batch_appearance=plot_batch_panel,
            section=plot_editor_section,
            changes=plot_editor_changes,
            reset_section=plot_editor_reset_section,
            reset_condition=plot_editor_reset_condition,
            changes_summary=plot_editor_changes_panel,
            gradient=plot_editor_gradient_panel,
            confirm_save=plot_editor_save_confirm,
            figure_height=plot_editor_height,
            figure_width=plot_editor_width,
            grid=plot_editor_grid,
            legend_location=plot_editor_legend_location,
            legend_visible=plot_editor_legend_visible,
            legend_title=plot_editor_legend_title,
            legend_label_fields=plot_editor_legend_label_fields,
            font_sizes=plot_editor_font_sizes,
            data_values=plot_editor_data_values,
            light_interval=plot_editor_light_schedule,
            master_visual_override=plot_editor_master_visual_override,
            master_apply=plot_editor_master_apply_panel,
            pane_split=plot_editor_pane_split,
            plot_selector=plot_editor_selector,
            recreation_selector=plot_editor_recreation_selector,
            reload=plot_editor_reload_button,
            save=plot_editor_save_button,
            series_styles=plot_editor_series,
            title=plot_editor_title,
            xlabel=plot_editor_xlabel,
            xlim=plot_editor_xlim,
            xscale=plot_editor_xscale,
            x_tick_rotation=plot_editor_x_tick_rotation,
            x_label_fields=plot_editor_x_label_fields,
            ylabel=plot_editor_ylabel,
            ylim=plot_editor_ylim,
            yscale=plot_editor_yscale,
        ),
    )
    return (plot_editor_panel,)


@app.cell
def _(
    browse_notice,
    interactive_curve_fit_panel,
    run_artifacts_panel,
    open_folder_button,
    open_hub_button,
    plot_editor_panel,
    plot_compare_panel,
    plot_recompute_panel,
    plot_rerun_panel,
    regenerate_button,
    record_editor_panel,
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
            experiment_record=record_editor_panel,
            interactive_curve_fit=interactive_curve_fit_panel,
            plot_editor=plot_editor_panel,
            plot_compare=plot_compare_panel,
            plot_recompute=plot_recompute_panel,
            plot_rerun=plot_rerun_panel,
            run_hub=run_artifacts_panel,
            runs=run_table,
        ),
    )
    return (browse_panel,)


@app.cell
def _(
    experiment_tabs,
    experiment_lifecycle_panel,
    mo,
    process_panel,
    setup_panel,
):
    experiment_panels = {
        "Set up a new run": setup_panel,
        "Process a run": process_panel,
    }
    active_experiment_panel = experiment_panels.get(
        experiment_tabs.value,
        setup_panel,
    )
    experiment_hub_panel = mo.vstack(
        [
            mo.md(
                "## Experiment Hub\n"
                "Create, configure, and process experiment runs through one "
                "setup-to-review lifecycle."
            ),
            experiment_lifecycle_panel,
            experiment_tabs,
            active_experiment_panel,
        ],
        gap=1,
    )
    return (experiment_hub_panel,)


@app.cell
def _(mo):
    study_reload_button = mo.ui.run_button(
        label="Reload family dossiers",
        kind="neutral",
    )
    return (study_reload_button,)


@app.cell
def _(FamilyDossierError, discover_family_dossiers, get_run_catalog_revision, study_reload_button):
    """Reload ledgers on explicit refresh or a successful catalog mutation."""

    _catalog_revision = get_run_catalog_revision()
    _study_dossier_reload_request = study_reload_button.value
    try:
        study_dossiers = discover_family_dossiers()
        study_dossier_error = None
    except FamilyDossierError as error:
        study_dossiers = ()
        study_dossier_error = str(error)
    return study_dossier_error, study_dossiers


@app.cell
def _(
    FamilySynthesisSnapshotError,
    discover_family_synthesis_snapshots,
    study_reload_button,
):
    """Read generated snapshots only when the Study Hub is refreshed."""

    _study_synthesis_reload_request = study_reload_button.value
    try:
        study_synthesis_snapshots = discover_family_synthesis_snapshots()
        study_synthesis_error = None
    except FamilySynthesisSnapshotError as error:
        study_synthesis_snapshots = ()
        study_synthesis_error = str(error)
    return study_synthesis_error, study_synthesis_snapshots


@app.cell
def _(StudyRecordError, source_from_dossier, study_dossiers):
    """Build searchable study sources from the already validated dossier list."""

    workspace_search_sources = []
    workspace_search_source_errors = []
    for dossier in study_dossiers:
        try:
            workspace_search_sources.append(
                source_from_dossier(
                    family_id=dossier.family_id,
                    title=dossier.title,
                    dossier_path=dossier.path,
                    run_ids=dossier.run_ids,
                )
            )
        except StudyRecordError as error:
            workspace_search_source_errors.append(str(error))
    return tuple(workspace_search_source_errors), tuple(workspace_search_sources)


@app.cell
def _(StudyRecordError, load_family_study, workspace_search_sources):
    workspace_search_studies = []
    workspace_search_study_errors = []
    for source in workspace_search_sources:
        try:
            study = load_family_study(source)
            if study is not None:
                workspace_search_studies.append(study)
        except StudyRecordError as error:
            workspace_search_study_errors.append(str(error))
    return tuple(workspace_search_study_errors), tuple(workspace_search_studies)


@app.cell
def _(build_workspace_search_index, run_records, study_dossiers, workspace_search_studies):
    workspace_search_index = build_workspace_search_index(
        run_records,
        study_dossiers,
        workspace_search_studies,
    )
    return (workspace_search_index,)


@app.cell
def _(mo):
    workspace_search_input = mo.ui.text(
        placeholder="Run ID, family, importer, conclusion, figure, or study text",
        label="Search runs, family dossiers, and family studies",
        full_width=True,
        debounce=300,
    )
    return (workspace_search_input,)


@app.cell
def _(search_workspace, workspace_search_index, workspace_search_input):
    workspace_search_results = search_workspace(
        workspace_search_index,
        workspace_search_input.value,
    )
    return (workspace_search_results,)


@app.cell
def _(
    get_workspace_search_selection,
    mo,
    option_label_for_value,
    set_workspace_search_selection,
    workspace_search_results,
):
    workspace_search_options = {
        f"{result.label} — {result.detail}": result.key
        for result in workspace_search_results
    }
    workspace_search_selector = mo.ui.dropdown(
        options=workspace_search_options,
        value=option_label_for_value(
            workspace_search_options,
            get_workspace_search_selection(),
        ),
        allow_select_none=True,
        searchable=True,
        label="Open search result",
        full_width=True,
        disabled=not workspace_search_options,
        on_change=set_workspace_search_selection,
    )
    return (workspace_search_selector,)


@app.cell
def _(select_search_result, workspace_search_results, workspace_search_selector):
    selected_workspace_search_result = select_search_result(
        workspace_search_results,
        workspace_search_selector.value,
    )
    return (selected_workspace_search_result,)


@app.cell
def _(mo, selected_workspace_search_result):
    workspace_search_open_button = mo.ui.run_button(
        label="Open selected result",
        kind="success",
        disabled=selected_workspace_search_result is None,
    )
    return (workspace_search_open_button,)


@app.cell
def _(
    HUB_TAB_LABELS,
    HubName,
    selected_workspace_search_result,
    set_selected_run_name,
    set_study_family_id,
    set_workspace_tab,
    workspace_search_open_button,
):
    if (
        workspace_search_open_button.value
        and selected_workspace_search_result is not None
    ):
        if selected_workspace_search_result.kind == "Run":
            set_selected_run_name(selected_workspace_search_result.target_id)
            set_workspace_tab(HUB_TAB_LABELS[HubName.RUN])
        else:
            set_study_family_id(selected_workspace_search_result.target_id)
            set_workspace_tab(HUB_TAB_LABELS[HubName.STUDY])
    return


@app.cell
def _(
    mo,
    search_view,
    workspace_search_input,
    workspace_search_open_button,
    workspace_search_results,
    workspace_search_selector,
    workspace_search_source_errors,
    workspace_search_study_errors,
):
    workspace_search_content = search_view.render_workspace_search(
        search_view.WorkspaceSearchState(
            query=workspace_search_input.value,
            results=workspace_search_results,
        ),
        search_view.WorkspaceSearchControls(
            open_result=workspace_search_open_button,
            result_selector=workspace_search_selector,
            search=workspace_search_input,
        ),
    )
    workspace_search_errors = (
        *workspace_search_source_errors,
        *workspace_search_study_errors,
    )
    workspace_search_panel = mo.accordion(
        {
            "Search all workspace records": mo.vstack(
                [
                    mo.callout("\n".join(workspace_search_errors), kind="warn")
                    if workspace_search_errors
                    else mo.md(""),
                    workspace_search_content,
                ],
                gap=0.75,
            )
        },
        lazy=False,
    )
    return (workspace_search_panel,)


@app.cell
def _(
    get_study_family_id,
    mo,
    option_label_for_value,
    set_study_family_id,
    study_dossiers,
):
    study_dossier_options = {
        (
            f"{dossier.title} ({dossier.family_id}) · "
            f"{len(dossier.run_ids)} runs · "
            f"{'interpreted' if dossier.has_curated_interpretation else 'needs interpretation'}"
        ): dossier.family_id
        for dossier in study_dossiers
    }
    study_dossier_selector = mo.ui.dropdown(
        options=study_dossier_options,
        value=option_label_for_value(
            study_dossier_options,
            get_study_family_id(),
        ),
        allow_select_none=False,
        searchable=True,
        label="Family dossier",
        full_width=True,
        disabled=not study_dossier_options,
        on_change=set_study_family_id,
    )
    return (study_dossier_selector,)


@app.cell
def _(mo, study_dossiers):
    study_family_scope_options = {
        f"{dossier.family_index} · {dossier.created_on} · {dossier.title} ({dossier.family_id})": dossier.family_id
        for dossier in study_dossiers
    }
    study_family_scope_selector = mo.ui.multiselect(
        options=study_family_scope_options,
        label="Families for a new synthesis",
        full_width=True,
    )
    return study_family_scope_options, study_family_scope_selector


@app.cell
def _(mo, study_family_scope_options, study_family_scope_selector):
    selected_family_ids = tuple(study_family_scope_selector.value or ())
    selected_labels = [
        label for label, family_id in study_family_scope_options.items()
        if family_id in selected_family_ids
    ]
    study_family_scope_hint = mo.md(
        "**Selected synthesis scope:** "
        + (", ".join(selected_labels) if selected_labels else "Choose one or more families.")
    )
    return study_family_scope_hint, selected_family_ids


@app.cell
def _(mo, study_synthesis_snapshots):
    study_synthesis_options = {
        f"{snapshot.scope_id} · {snapshot.version} · {len(snapshot.run_ids)} runs · {snapshot.generated_at}": snapshot.key
        for snapshot in study_synthesis_snapshots
    }
    study_synthesis_selector = mo.ui.dropdown(
        options=study_synthesis_options,
        value=next(iter(study_synthesis_options), None),
        allow_select_none=not study_synthesis_options,
        searchable=True,
        label="Family Synthesis version",
        full_width=True,
        disabled=not study_synthesis_options,
    )
    return (study_synthesis_selector,)


@app.cell
def _(select_family_synthesis_snapshot, study_synthesis_selector, study_synthesis_snapshots):
    selected_study_synthesis = select_family_synthesis_snapshot(
        study_synthesis_snapshots, study_synthesis_selector.value
    )
    return (selected_study_synthesis,)


@app.cell
def _(mo, selected_study_synthesis):
    study_open_synthesis_button = mo.ui.run_button(
        label="Open synthesis Markdown",
        kind="neutral",
        disabled=selected_study_synthesis is None,
    )
    return (study_open_synthesis_button,)


@app.cell
def _(mo, open_local_path, selected_study_synthesis, study_open_synthesis_button):
    if not study_open_synthesis_button.value:
        study_synthesis_feedback = mo.md("")
    elif selected_study_synthesis is None:
        study_synthesis_feedback = mo.callout("Select a Family Synthesis first.", kind="danger")
    else:
        try:
            open_local_path(selected_study_synthesis.path)
            study_synthesis_feedback = mo.callout(
                f"Opened {selected_study_synthesis.path.name}.", kind="success"
            )
        except Exception as error:
            study_synthesis_feedback = mo.callout(str(error), kind="danger")
    return (study_synthesis_feedback,)


@app.cell
def _(select_family_dossier, study_dossier_selector, study_dossiers):
    selected_study_dossier = select_family_dossier(
        study_dossiers,
        study_dossier_selector.value,
    )
    return (selected_study_dossier,)


@app.cell
def _(mo, run_records, selected_study_dossier):
    known_run_statuses = {record.name: record.status for record in run_records}
    study_run_options = {
        f"{run_id} · {known_run_statuses.get(run_id, 'not available')}": run_id
        for run_id in (
            selected_study_dossier.run_ids
            if selected_study_dossier is not None
            else ()
        )
    }
    study_run_selector = mo.ui.dropdown(
        options=study_run_options,
        value=next(iter(study_run_options), None),
        allow_select_none=False,
        searchable=True,
        label="Source run",
        full_width=True,
        disabled=not study_run_options,
    )
    return known_run_statuses, study_run_selector


@app.cell
def _(known_run_statuses, mo, selected_study_dossier, study_run_selector):
    study_open_dossier_button = mo.ui.run_button(
        label="Open source Markdown",
        kind="neutral",
        disabled=selected_study_dossier is None,
    )
    study_open_run_button = mo.ui.run_button(
        label="Open selected run in Run Hub",
        kind="success",
        disabled=(
            study_run_selector.value is None
            or study_run_selector.value not in known_run_statuses
        ),
    )
    return (
        study_open_dossier_button,
        study_open_run_button,
        study_run_selector,
    )


@app.cell
def _(
    HUB_TAB_LABELS,
    HubName,
    open_local_path,
    selected_study_dossier,
    set_selected_run_name,
    set_workspace_tab,
    study_open_dossier_button,
    study_open_run_button,
    study_run_selector,
):
    study_action_error = None
    study_action_message = None
    if study_open_dossier_button.value:
        try:
            if selected_study_dossier is None:
                raise ValueError("Select a family dossier first.")
            open_local_path(selected_study_dossier.path)
            study_action_message = (
                f"Opened {selected_study_dossier.path.name}."
            )
        except Exception as error:
            study_action_error = str(error)
    elif study_open_run_button.value:
        selected_source_run = study_run_selector.value
        if selected_source_run is None:
            study_action_error = "Select an available source run first."
        else:
            set_selected_run_name(selected_source_run)
            set_workspace_tab(HUB_TAB_LABELS[HubName.RUN])
            study_action_message = (
                f"Opened {selected_source_run} in Run Hub."
            )
    return study_action_error, study_action_message


@app.cell
def _(mo, study_action_error, study_action_message):
    if study_action_error is not None:
        study_action_feedback = mo.callout(study_action_error, kind="danger")
    elif study_action_message is not None:
        study_action_feedback = mo.callout(study_action_message, kind="success")
    else:
        study_action_feedback = mo.md("")
    return (study_action_feedback,)


@app.cell
def _(
    mo,
    selected_study_dossier,
    study_action_feedback,
    study_dossier_error,
    study_dossier_selector,
    study_dossiers,
    study_family_scope_hint,
    study_family_scope_selector,
    study_open_dossier_button,
    study_open_run_button,
    study_open_synthesis_button,
    study_reload_button,
    study_run_selector,
    study_synthesis_error,
    study_synthesis_feedback,
    study_synthesis_selector,
    study_synthesis_snapshots,
    study_view,
    selected_study_synthesis,
):
    study_hub_panel = study_view.render_study_hub(
        study_view.StudyHubState(
            error=study_dossier_error or study_synthesis_error,
            dossiers=study_dossiers,
            selected=selected_study_dossier,
            snapshots=study_synthesis_snapshots,
            selected_snapshot=selected_study_synthesis,
        ),
        study_view.StudyHubControls(
            dossier_selector=study_dossier_selector,
            open_dossier=study_open_dossier_button,
            open_run=study_open_run_button,
            reload=study_reload_button,
            run_selector=study_run_selector,
            feedback=study_action_feedback,
            family_scope_selector=mo.vstack(
                [study_family_scope_selector, study_family_scope_hint], gap=0.25
            ),
            snapshot_selector=study_synthesis_selector,
            open_snapshot=mo.vstack(
                [study_open_synthesis_button, study_synthesis_feedback], gap=0.25
            ),
        ),
    )
    return (study_hub_panel,)


@app.cell
def _(mo):
    get_study_editor_draft, set_study_editor_draft = mo.state((None, {}))
    get_study_editor_feedback, set_study_editor_feedback = mo.state(
        (None, None, None)
    )
    get_study_editor_revision, set_study_editor_revision = mo.state(0)
    return (
        get_study_editor_draft,
        get_study_editor_feedback,
        get_study_editor_revision,
        set_study_editor_draft,
        set_study_editor_feedback,
        set_study_editor_revision,
    )


@app.cell
def _(StudyRecordError, selected_study_dossier, source_from_dossier):
    selected_study_source = None
    study_source_error = None
    if selected_study_dossier is not None:
        try:
            selected_study_source = source_from_dossier(
                family_id=selected_study_dossier.family_id,
                title=selected_study_dossier.title,
                dossier_path=selected_study_dossier.path,
                run_ids=selected_study_dossier.run_ids,
            )
        except StudyRecordError as error:
            study_source_error = str(error)
    return selected_study_source, study_source_error


@app.cell
def _(mo):
    study_record_reload_button = mo.ui.run_button(
        label="Reload family study from disk",
        kind="neutral",
    )
    return (study_record_reload_button,)


@app.cell
def _(
    StudyRecordError,
    get_study_editor_revision,
    load_family_study,
    selected_study_source,
    study_record_reload_button,
):
    study_reload_request = study_record_reload_button.value
    study_loaded_revision = get_study_editor_revision()
    study_record = None
    study_record_error = None
    if selected_study_source is not None:
        try:
            study_record = load_family_study(selected_study_source)
        except StudyRecordError as error:
            study_record_error = str(error)
    return study_loaded_revision, study_record, study_record_error


@app.cell
def _(
    STUDY_EDITABLE_SECTIONS,
    get_study_editor_draft,
    set_study_editor_draft,
    study_record,
):
    if study_record is None:
        study_draft_key = None
        study_draft_sections = {}
    else:
        study_draft_key = (str(study_record.path), study_record.source_sha256)
        stored_study_draft = get_study_editor_draft()
        if stored_study_draft[0] != study_draft_key:
            study_draft_sections = {
                name: study_record.section(name).content
                for name in STUDY_EDITABLE_SECTIONS
            }
            set_study_editor_draft((study_draft_key, study_draft_sections))
        else:
            study_draft_sections = stored_study_draft[1]
    return study_draft_key, study_draft_sections


@app.cell
def _(STUDY_EDITABLE_SECTIONS, mo, study_record):
    study_section_options = {
        name: name for name in STUDY_EDITABLE_SECTIONS if study_record is not None
    }
    study_section_selector = mo.ui.dropdown(
        options=study_section_options,
        value=next(iter(study_section_options), None),
        allow_select_none=True,
        label="Study section",
        full_width=True,
        disabled=not study_section_options,
    )
    return (study_section_selector,)


@app.cell
def _(
    mo,
    set_study_editor_draft,
    study_draft_key,
    study_draft_sections,
    study_section_selector,
):
    selected_study_section = study_section_selector.value
    study_section_content = study_draft_sections.get(selected_study_section, "")

    def set_study_section_content(value):
        updated_sections = dict(study_draft_sections)
        if selected_study_section is not None:
            updated_sections[selected_study_section] = value
        set_study_editor_draft((study_draft_key, updated_sections))

    study_section_editor = mo.ui.code_editor(
        value=study_section_content,
        language="markdown",
        min_height=260,
        max_height=620,
        show_copy_button=True,
        debounce=500,
        label="Curator-owned Markdown",
        disabled=selected_study_section is None,
        on_change=set_study_section_content,
    )
    return study_section_editor, selected_study_section


@app.cell
def _(mo, study_record):
    study_refresh_source = mo.ui.checkbox(
        label="Refresh generated source context from the current family dossier in this save",
        disabled=study_record is None,
    )
    return (study_refresh_source,)


@app.cell
def _(
    StudyRecordError,
    StudyUpdate,
    plan_study_create,
    plan_study_update,
    selected_study_source,
    study_draft_sections,
    study_record,
    study_refresh_source,
):
    study_create_plan = None
    study_update_plan = None
    study_plan_error = None
    try:
        if selected_study_source is not None and study_record is None:
            study_create_plan = plan_study_create(selected_study_source)
        elif study_record is not None:
            study_text_updates = {
                name: content
                for name, content in study_draft_sections.items()
                if content != study_record.section(name).content
            }
            study_update_plan = plan_study_update(
                study_record,
                StudyUpdate(
                    text_by_section=study_text_updates,
                    refresh_source=study_refresh_source.value,
                ),
            )
    except StudyRecordError as error:
        study_plan_error = str(error)
    return study_create_plan, study_plan_error, study_update_plan


@app.cell
def _(mo, study_create_plan):
    study_create_confirm = mo.ui.checkbox(
        label="I reviewed the initial study template and want to create it.",
        disabled=study_create_plan is None,
    )
    return (study_create_confirm,)


@app.cell
def _(mo, study_create_confirm, study_create_plan):
    study_create_button = mo.ui.run_button(
        label="Create family study",
        kind="success",
        disabled=study_create_plan is None or not study_create_confirm.value,
    )
    return (study_create_button,)


@app.cell
def _(mo, study_plan_error, study_update_plan):
    study_save_confirm = mo.ui.checkbox(
        label="I reviewed the proposed study diff and want to save it.",
        disabled=(
            study_plan_error is not None
            or study_update_plan is None
            or not study_update_plan.changed
        ),
    )
    return (study_save_confirm,)


@app.cell
def _(mo, study_plan_error, study_save_confirm, study_update_plan):
    study_save_button = mo.ui.run_button(
        label="Save family study",
        kind="success",
        full_width=True,
        disabled=(
            study_plan_error is not None
            or study_update_plan is None
            or not study_update_plan.changed
            or not study_save_confirm.value
        ),
    )
    return (study_save_button,)


@app.cell
def _(
    StudyRecordError,
    get_study_editor_feedback,
    get_study_editor_revision,
    selected_study_source,
    set_study_editor_feedback,
    set_study_editor_revision,
    study_create_button,
    study_create_plan,
    study_save_button,
    study_update_plan,
    write_study_create,
    write_study_update,
):
    study_feedback_key = (
        selected_study_source.family_id if selected_study_source is not None else None
    )
    stored_study_feedback = get_study_editor_feedback()
    if stored_study_feedback[0] == study_feedback_key:
        study_save_error = stored_study_feedback[1]
        study_save_message = stored_study_feedback[2]
    else:
        study_save_error = None
        study_save_message = None
        set_study_editor_feedback((study_feedback_key, None, None))

    try:
        if study_create_button.value and study_create_plan is not None:
            path = write_study_create(study_create_plan)
            study_save_error = None
            study_save_message = f"Created family study: {path}."
            set_study_editor_revision(get_study_editor_revision() + 1)
        elif study_save_button.value and study_update_plan is not None:
            path = write_study_update(study_update_plan)
            study_save_error = None
            study_save_message = (
                f"Saved family study: {path}." if path else "No study changes to save."
            )
            set_study_editor_revision(get_study_editor_revision() + 1)
    except StudyRecordError as error:
        study_save_error = str(error)
        study_save_message = None
    if study_create_button.value or study_save_button.value:
        set_study_editor_feedback(
            (study_feedback_key, study_save_error, study_save_message)
        )
    return study_save_error, study_save_message


@app.cell
def _(
    study_create_button,
    study_create_confirm,
    study_create_plan,
    study_plan_error,
    study_record,
    study_record_error,
    study_record_reload_button,
    study_refresh_source,
    study_save_button,
    study_save_confirm,
    study_save_error,
    study_save_message,
    study_section_editor,
    study_section_selector,
    study_source_error,
    study_update_plan,
    study_editor_view,
):
    combined_study_error = study_source_error or study_record_error or study_plan_error
    study_editor_panel = study_editor_view.render_study_editor(
        study_editor_view.StudyEditorState(
            error=combined_study_error,
            study=study_record,
            create_plan=study_create_plan,
            update_plan=study_update_plan,
            save_error=study_save_error,
            save_message=study_save_message,
        ),
        study_editor_view.StudyEditorControls(
            create=study_create_button,
            create_confirm=study_create_confirm,
            editor=study_section_editor,
            refresh_source=study_refresh_source,
            reload=study_record_reload_button,
            save=study_save_button,
            save_confirm=study_save_confirm,
            section=study_section_selector,
        ),
    )
    return (study_editor_panel,)


@app.cell
def _(mo, study_editor_panel, study_hub_panel):
    study_workspace_panel = mo.vstack(
        [
            study_hub_panel,
            mo.accordion(
                {"Create or edit the selected family study": study_editor_panel},
                lazy=False,
            ),
        ],
        gap=1,
    )
    return (study_workspace_panel,)


@app.cell
def _(mo):
    from functions.main_hub.plasmid_browser import discover_plasmid_maps, filter_plasmid_maps
    from functions.main_hub.views.plasmids import render_plasmid_gallery

    plasmid_refresh = mo.ui.run_button(label="Refresh maps", kind="neutral")
    plasmid_search = mo.ui.text(label="Search plasmids", full_width=True)
    return discover_plasmid_maps, filter_plasmid_maps, plasmid_refresh, plasmid_search, render_plasmid_gallery


@app.cell
def _(HubName, discover_plasmid_maps, plasmid_refresh, workspace_route):
    plasmid_refresh_request = plasmid_refresh.value
    plasmid_maps, plasmid_error = (), None
    if workspace_route.hub == HubName.PLASMID:
        try:
            plasmid_maps = discover_plasmid_maps()
        except (OSError, ValueError) as error:
            plasmid_error = str(error)
    return plasmid_maps, plasmid_error


@app.cell
def _(mo, plasmid_maps):
    plasmid_category = mo.ui.dropdown(
        options=["All", *dict.fromkeys(item.category for item in plasmid_maps)],
        value="All", label="Category", full_width=True, allow_select_none=False)
    return (plasmid_category,)


@app.cell
def _(filter_plasmid_maps, plasmid_category, plasmid_error, plasmid_maps,
      plasmid_refresh, plasmid_search, render_plasmid_gallery):
    plasmid_visible = filter_plasmid_maps(plasmid_maps, query=plasmid_search.value,
                                          category=plasmid_category.value)
    plasmid_hub_panel = render_plasmid_gallery(plasmid_visible, total=len(plasmid_maps),
        search=plasmid_search, category=plasmid_category, refresh=plasmid_refresh, error=plasmid_error)
    return (plasmid_hub_panel,)


@app.cell
def _(
    HubName,
    browse_panel,
    experiment_hub_panel,
    mo,
    plasmid_hub_panel,
    refresh_runs,
    run_selector,
    selected_summary,
    study_workspace_panel,
    workspace_search_panel,
    workspace_route,
    workspace_tabs,
):
    hub_panels = {
        HubName.EXPERIMENT: experiment_hub_panel,
        HubName.RUN: browse_panel,
        HubName.STUDY: study_workspace_panel,
        HubName.PLASMID: plasmid_hub_panel,
    }
    active_panel = hub_panels[workspace_route.hub]

    mo.vstack(
        [
            mo.md(
                "# Experiment main hub\n"
                "Use one workspace to set up and process runs, inspect run-level "
                "results, and synthesize experimental families."
            ),
            workspace_search_panel,
            mo.hstack(
                [run_selector, refresh_runs],
                widths=[1, 0],
                align="end",
                wrap=True,
                gap=1,
            ),
            selected_summary,
            workspace_tabs,
            active_panel,
        ],
        gap=1.25,
    )
    return


if __name__ == "__main__":
    app.run()
