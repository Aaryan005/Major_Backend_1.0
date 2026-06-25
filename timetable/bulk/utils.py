import pandas as pd
import io
from io import BytesIO


def read_file(file_obj):

    name = getattr(file_obj, "name", "").lower()
    data = file_obj.read()

    if name.endswith(".csv") or name.endswith(".txt"):
        decoded = data.decode("utf-8")
        df = pd.read_csv(io.StringIO(decoded))
    else:
        df = pd.read_excel(BytesIO(data))

    df.columns = [c.strip().lower() for c in df.columns]

    return df