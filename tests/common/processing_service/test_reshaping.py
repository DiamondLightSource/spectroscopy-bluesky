import numpy as np
import pytest
from h5py import Dataset, File
from numpy.typing import NDArray
from test_data_processor import get_dataset

from spectroscopy_bluesky.common.processing_service import ShapeParameters
from spectroscopy_bluesky.common.processing_service.backend import (
    HdfDataWriter,
)


@pytest.fixture
def temporary_test_directory(tmp_path):
    return str(tmp_path)


def create_reshaped_data(
    dir_path: str,
    tot_num_frames: int,
    vals_per_row: int,
    snake_fill: bool = False,
) -> tuple[NDArray, NDArray]:

    processed_h5_path = str(dir_path + "/reshaped_data.h5")
    source_data = np.arange(0, tot_num_frames, 1.0)

    reshape_params = ShapeParameters(vals_per_row=vals_per_row, snake_fill=snake_fill)
    writer = HdfDataWriter(processed_h5_path)
    writer.add_shape_parameters("data", shape_params=reshape_params)
    writer.add_data({"data": source_data[:]})
    writer.close()

    with File(processed_h5_path) as processed:
        reshaped_data = get_dataset(processed, "data")[:]
        return source_data, reshaped_data


@pytest.mark.parametrize("snake", [True, False])
def test_reshaping_fully_filled(temporary_test_directory: str, snake: bool):
    tot_num_frames = 1000
    vals_per_row = 25
    source_data, reshaped_data = create_reshaped_data(
        temporary_test_directory, tot_num_frames, vals_per_row, snake_fill=snake
    )

    assert source_data.shape == (tot_num_frames,)

    num_rows = tot_num_frames // vals_per_row
    assert reshaped_data.shape == (num_rows, vals_per_row)
    for i in range(num_rows):
        row_data = reshaped_data[i][:]
        if snake and i % 2 == 1:
            row_data = np.flip(row_data)
        orig_data = source_data[vals_per_row * i : vals_per_row * (i + 1)][:]
        print(f"{i}\n{row_data}\n{orig_data}")
        assert np.array_equal(row_data, orig_data)


@pytest.mark.parametrize("snake", [True, False])
def test_append_new_data(temporary_test_directory, snake):
    num_frames = 100
    vals_per_row = 20

    data = np.arange(0, num_frames, 1.0)

    writer = HdfDataWriter(temporary_test_directory + "/output.h5")
    writer.add_shape_parameters(
        "data",
        shape_params=ShapeParameters(vals_per_row=vals_per_row, snake_fill=snake),
    )

    def get_unfilled_values(num_values):
        return np.array([-1] * num_values)

    # Write partial 1st row
    writer.add_data({"data": data[0:10]})

    # Check file has been created and a Dataset has been created
    assert writer.h5_file is not None
    h5_dataset = writer.h5_file["data"]
    assert type(h5_dataset) is Dataset

    assert h5_dataset.shape == (1, 20)
    assert np.array_equal(h5_dataset[0, 0:10], data[0:10])
    assert np.array_equal(h5_dataset[0, 10:20], get_unfilled_values(10))

    # Add some more data to the first row
    writer.add_data({"data": data[10:18]})
    assert h5_dataset.shape == (1, 20)
    assert np.array_equal(h5_dataset[0, 0:18], data[0:18])
    assert np.array_equal(h5_dataset[0, 18:20], get_unfilled_values(2))

    # Add some more data to make a complete first row
    # and partial 2nd row
    writer.add_data({"data": data[18:30]})
    assert h5_dataset.shape == (2, 20)
    assert np.array_equal(h5_dataset[0, :], data[0:20])
    if snake:
        assert np.array_equal(h5_dataset[1, 10:20], np.flip(data[20:30]))
        assert np.array_equal(h5_dataset[1, 0:10], get_unfilled_values(10))
    else:
        assert np.array_equal(h5_dataset[1, 0:10], data[20:30])
        assert np.array_equal(h5_dataset[1, 10:20], get_unfilled_values(10))

    # Add 10 more values to complete the 2nd row
    writer.add_data({"data": data[30:40]})
    assert h5_dataset.shape == (2, 20)
    if snake:
        assert np.array_equal(h5_dataset[1, :], np.flip(data[20:40]))
    else:
        assert np.array_equal(h5_dataset[1, :], data[20:40])

    # Add the rest of the data - should now have 5 completely full rows
    # Check they all match the expected data
    writer.add_data({"data": data[40:100]})
    assert h5_dataset.shape == (5, 20)
    row_data = data.reshape((5, 20))
    if snake:
        row_data[1][0:20] = np.flip(row_data[1])
        row_data[3][0:20] = np.flip(row_data[3])
    assert np.array_equal(h5_dataset, row_data)


@pytest.mark.parametrize("snake", [True, False])
def test_append_new_data_reverse_fill(temporary_test_directory, snake):
    num_frames = 100
    vals_per_row = 20

    data = np.arange(0, num_frames, 1.0)

    writer = HdfDataWriter(temporary_test_directory + "/output.h5")
    writer.add_shape_parameters(
        "data",
        shape_params=ShapeParameters(
            vals_per_row=vals_per_row, snake_fill=snake, fill_direction=-1
        ),
    )

    def get_unfilled_values(num_values):
        return np.array([-1] * num_values)

    # Write partial 1st row
    writer.add_data({"data": data[0:10]})

    # Check file has been created and a Dataset has been created
    assert writer.h5_file is not None
    h5_dataset = writer.h5_file["data"]
    assert type(h5_dataset) is Dataset

    assert h5_dataset.shape == (1, 20)
    assert np.array_equal(h5_dataset[0, 0:10], get_unfilled_values(10))
    assert np.array_equal(h5_dataset[0, 10:20], np.flip(data[0:10]))

    # Add some more data to the first row
    writer.add_data({"data": data[10:18]})
    assert h5_dataset.shape == (1, 20)
    assert np.array_equal(h5_dataset[0, 0:2], get_unfilled_values(2))
    assert np.array_equal(h5_dataset[0, 2:20], np.flip(data[0:18]))

    # Add some more data to make a complete first row
    # and partial 2nd row
    writer.add_data({"data": data[18:30]})
    assert h5_dataset.shape == (2, 20)
    assert np.array_equal(h5_dataset[0, :], np.flip(data[0:20]))
    if snake:
        assert np.array_equal(h5_dataset[1, 0:10], data[20:30])
        assert np.array_equal(h5_dataset[1, 10:20], get_unfilled_values(10))
    else:
        assert np.array_equal(h5_dataset[1, 0:10], get_unfilled_values(10))
        assert np.array_equal(h5_dataset[1, 10:20], np.flip(data[20:30]))

    # Add 10 more values to complete the 2nd row
    writer.add_data({"data": data[30:40]})
    assert h5_dataset.shape == (2, 20)
    if snake:
        assert np.array_equal(h5_dataset[1, :], data[20:40])
    else:
        assert np.array_equal(h5_dataset[1, :], np.flip(data[20:40]))

    # Add the rest of the data - should now have 5 completely full rows
    # Check they all match the expected data
    writer.add_data({"data": data[40:100]})
    assert h5_dataset.shape == (5, 20)
    row_data = data.reshape((5, 20))
    # reverse everything
    for i, row in enumerate(row_data):
        if i % 2 == 0 or (not snake and i % 2 > 0):
            row[0:20] = np.flip(row)

    assert np.array_equal(h5_dataset, row_data)
