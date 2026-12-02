MODELS = ["air", "direct_chip", "hybrid"]

rule all:
    input:
        expand("results/{model}_timeseries.csv", model=MODELS),
        expand("results/{model}_summary.json", model=MODELS),
        "results/model_comparison.csv",
        "results/model_comparison.md",
        "figures/energy_water_comparison.png",
        "figures/temperature_comparison.png",
        "validation/validation_report.json",
        "results/sustainability_cost_analysis.md",
        "advanced_poster/figures/01_system_dynamics.png",
        "advanced_poster/figures/02_energy_composition.png",
        "advanced_poster/figures/03_improvement_lollipop.png",
        "advanced_poster/figures/04_sustainability_tradeoff_map.png",
        "advanced_poster/figures/05_hourly_power_demand.png",
        "advanced_poster/figures/06_load_scalability.png",
        "advanced_poster/figures/07_capture_cop_sensitivity.png",
        "advanced_poster/figures/08_numerical_validation.png",
        "advanced_poster/figures/09_operating_cost_waterfall.png",
        "advanced_poster/figures/10_results_dashboard.png"

rule simulate:
    input:
        config="config/oasis_config.json",
        script="scripts/run_model.py",
        module="oasis/models.py"
    output:
        csv="results/{model}_timeseries.csv",
        summary="results/{model}_summary.json"
    params:
        model=lambda wildcards: wildcards.model
    shell:
        "python scripts/run_model.py --config {input.config} --model {params.model} --csv {output.csv} --summary {output.summary}"

rule compare:
    input:
        summaries=expand("results/{model}_summary.json", model=MODELS),
        csvs=expand("results/{model}_timeseries.csv", model=MODELS),
        script="scripts/compare_models.py"
    output:
        table="results/model_comparison.csv",
        markdown="results/model_comparison.md",
        figure="figures/energy_water_comparison.png",
        temperature_figure="figures/temperature_comparison.png"
    shell:
        "python scripts/compare_models.py --summaries {input.summaries} --csvs {input.csvs} --table {output.table} --markdown {output.markdown} --figure {output.figure} --temperature-figure {output.temperature_figure}"

rule validate:
    input:
        config="config/oasis_config.json",
        summaries=expand("results/{model}_summary.json", model=MODELS),
        script="scripts/validate_models.py",
        module="oasis/models.py"
    output:
        "validation/validation_report.json"
    shell:
        "python scripts/validate_models.py --config {input.config} --output {output}"

rule analysis:
    input:
        summaries=expand("results/{model}_summary.json", model=MODELS),
        validation="validation/validation_report.json",
        script="scripts/write_analysis.py"
    output:
        "results/sustainability_cost_analysis.md"
    shell:
        "python scripts/write_analysis.py --summaries {input.summaries} --validation {input.validation} --output {output}"

rule advanced_figures:
    input:
        config="config/oasis_config.json",
        module="oasis/models.py",
        script="scripts/generate_advanced_figures.py",
        validation="validation/validation_report.json"
    output:
        "advanced_poster/figures/01_system_dynamics.png",
        "advanced_poster/figures/02_energy_composition.png",
        "advanced_poster/figures/03_improvement_lollipop.png",
        "advanced_poster/figures/04_sustainability_tradeoff_map.png",
        "advanced_poster/figures/05_hourly_power_demand.png",
        "advanced_poster/figures/06_load_scalability.png",
        "advanced_poster/figures/07_capture_cop_sensitivity.png",
        "advanced_poster/figures/08_numerical_validation.png",
        "advanced_poster/figures/09_operating_cost_waterfall.png",
        "advanced_poster/figures/10_results_dashboard.png"
    shell:
        "PYTHONPATH=. python scripts/generate_advanced_figures.py"
