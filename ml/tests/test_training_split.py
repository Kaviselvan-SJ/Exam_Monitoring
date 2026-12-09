import pandas as pd

from train import training_splits


def test_training_partitions_have_disjoint_student_groups():
    dataset = pd.DataFrame(
        {"student_id": f"student-{student}", "duration": student + visit, "label": str(student % 3)}
        for student in range(60)
        for visit in range(2)
    )
    frames, targets, scaler, _, _ = training_splits(dataset)
    groups = [set(dataset.iloc[frame.index]["student_id"]) for frame in frames]
    assert not (groups[0] & groups[1] or groups[0] & groups[2] or groups[1] & groups[2])
    assert set.union(*groups) == set(dataset["student_id"])
    assert all(len(set(values)) == 3 for values in targets)
    assert scaler.mean_[0] == dataset.iloc[frames[0].index]["duration"].mean()
