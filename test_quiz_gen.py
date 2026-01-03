# test_quiz_gen.py
from pathlib import Path

from quiz_gen import generate_quiz_with_llama


def main():
    # Build path safely (works on Windows and avoids escape issues)
    summary_path = (
        Path("output_files_db")
        / "Object_Oriented_Programming_OOP_explained_in_3_minutes"
        / "text"
        / "Object_Oriented_Programming_OOP_explained_in_3_minutes_audio_transcribe.txt"
    )

    with summary_path.open("r", encoding="utf-8") as f:
        summary_text = f.read()

    def progress(percent, message):
        print(f"[{percent}%] {message}")

    questions = generate_quiz_with_llama(
        transcription_text=summary_text,
        num_questions=5,
        include_mcq=True,
        include_true_false=True,
        progress_callback=progress,
    )

    print("\nGenerated questions:")
    for q in questions:
        print(q)


if __name__ == "__main__":
    main()