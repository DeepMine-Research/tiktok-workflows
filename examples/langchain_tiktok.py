"""Load a TikTok Transcripts JSON export as LangChain documents."""
import argparse
from transcript_documents import read_records


def load_documents(path):
    from langchain_core.documents import Document

    return [Document(id=key, page_content=body, metadata=meta)
            for key, body, meta in read_records(path)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset")
    for doc in load_documents(parser.parse_args().dataset):
        print(doc.model_dump_json())
