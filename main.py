import os

import openreview.api
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv
from tqdm import tqdm

# Load environment variables
load_dotenv()


def download_single_paper(client, note, save_dir):
    """
    Single paper download task, designed for multi-threaded execution.
    """
    try:
        if "pdf" not in note.content or not note.content["pdf"]["value"]:
            return "No PDF"

        file_name = f"submission_{note.number}.pdf"
        file_path = os.path.join(save_dir, file_name)

        if os.path.exists(file_path):
            return "Skipped (Exists)"

        pdf_binary = client.get_attachment(field_name="pdf", id=note.id)
        with open(file_path, "wb") as op:
            op.write(pdf_binary)

        return "Success"

    except Exception as e:
        return f"Error: {str(e)}"


def get_papers_parallel(client, conference_name, conference_year, max_workers=5):
    save_dir = os.path.join(conference_name, conference_year)
    os.makedirs(save_dir, exist_ok=True)

    venue_id = f"{conference_name}.cc/{conference_year}/Conference"
    print(f"[{venue_id}] Retrieving paper list metadata...")

    try:
        notes = client.get_all_notes(content={"venueid": venue_id})
    except Exception as e:
        print(f"Failed to retrieve list: {e}")
        return

    total_papers = len(notes)
    print(
        f"Found {total_papers} papers. Starting download with {max_workers} threads..."
    )

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_note = {
            executor.submit(download_single_paper, client, note, save_dir): note.number
            for note in notes
        }

        for future in tqdm(
            as_completed(future_to_note), total=total_papers, unit="paper"
        ):
            note_num = future_to_note[future]
            try:
                future.result()
            except Exception as exc:
                tqdm.write(f"Paper {note_num} generated an exception: {exc}")


def main():
    username = os.getenv("OPENREVIEW_USER")
    password = os.getenv("OPENREVIEW_PASSWORD")

    if not username or not password:
        print("Error: OPENREVIEW_USER or OPENREVIEW_PASSWORD not found in .env file.")
        return

    try:
        client = openreview.api.OpenReviewClient(
            baseurl="https://api2.openreview.net",
            username=username,
            password=password,
        )
    except Exception as e:
        print(f"Login failed: {e}")
        return

    conference_name = "ICLR"
    conference_year = "2026"

    get_papers_parallel(client, conference_name, conference_year, max_workers=5)


if __name__ == "__main__":
    main()
