from enum import Enum


class DataDownloadType(str, Enum):
    DATADOWNLOAD = "DataDownload"

    def __str__(self) -> str:
        return str(self.value)
