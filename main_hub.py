#!/usr/bin/env python3
"""Local Marimo control surface for experiment setup, processing, and browsing."""

import marimo

__generated_with = "0.23.14"
app = marimo.App(width="full")


@app.cell
def _(mo):
    get_active_workflow, set_active_workflow = mo.state(
        "1 · Set up a new run"
    )
    return get_active_workflow, set_active_workflow


@app.cell
def _():
    from pathlib import Path

    import marimo as mo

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
        build_pipeline_stdin,
        copy_source_files,
        discover_runs,
        launch_template_designer,
        matching_source_files,
        mo,
        open_local_path,
        regenerate_report,
        run_pipeline,
    )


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
    get_active_workflow,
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
    copied_sources,
    drive_source_files,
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
    set_active_workflow,
):
    active_workflow = get_active_workflow()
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
    setup_panel = mo.vstack(
        [
            mo.md(
                "### Set up a new run\n"
                "Start the existing desktop plate-layout designer with a prefilled "
                "experiment name. It will continue generating `template.xlsx`, "
                "`plate_setup.xlsx`, `master_config.yaml`, and `gen_template_info.yaml`."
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
            mo.ui.tabs(
                {
                    "1 · Set up a new run": setup_panel,
                    "2 · Process a run": process_panel,
                    "3 · Browse results": browse_panel,
                },
                value=active_workflow,
                on_change=set_active_workflow,
                lazy=False,
            ),
        ],
        gap=1.25,
    )
    return


if __name__ == "__main__":
    app.run()
