"""Buka notebook klasifikasi diabetes di Google Colab."""

import webbrowser


COLAB_NOTEBOOK_URL = (
    "https://colab.research.google.com/github/"
    "hssr-citizen/Teman-cek-diabetes/blob/main/"
    "notebook_klasifikasi_diabetes.ipynb"
)


def main() -> None:
    opened = webbrowser.open(COLAB_NOTEBOOK_URL)
    if opened:
        print("Notebook dibuka di browser. Jalankan selnya di Google Colab.")
    else:
        print("Buka tautan Google Colab ini secara manual:")
        print(COLAB_NOTEBOOK_URL)


if __name__ == "__main__":
    main()
