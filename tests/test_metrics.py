from resume_builder.schemas import BuildMetrics, StageMetrics


def test_build_metrics_roll_up_token_counts() -> None:
    metrics = BuildMetrics.from_stage_metrics(
        [
            StageMetrics(
                stage="extract_profile",
                latency_seconds=1.1,
                input_tokens=100,
                output_tokens=50,
                total_tokens=150,
            ),
            StageMetrics(
                stage="resume_drafting",
                latency_seconds=2.2,
                input_tokens=120,
                output_tokens=80,
                total_tokens=200,
            ),
        ],
        total_latency_seconds=3.3,
    )

    assert metrics.total_latency_seconds == 3.3
    assert metrics.total_input_tokens == 220
    assert metrics.total_output_tokens == 130
    assert metrics.total_tokens == 350
