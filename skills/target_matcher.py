from skills.target_locator import find_targets

MIN_SCORE = 65
MIN_OCR_CONFIDENCE = 70


def match_targets(keyword):
    if not keyword or not keyword.strip():
        return []

    result = find_targets(keyword)

    if result.get("error"):
        return []

    matches = []

    for item in result.get("matches", []):
        confidence = item.get("confidence", 0)
        similarity = item.get("match_score", 0)

        if confidence < MIN_OCR_CONFIDENCE:
            continue

        combined = similarity * 0.7 + confidence * 0.3

        if combined < MIN_SCORE:
            continue

        matches.append({
            **item,
            "similarity": round(similarity, 1),
            "match_score": round(combined, 1),
            "center_x": item["x"],
            "center_y": item["y"],
        })

    matches.sort(
        key=lambda item: item["match_score"],
        reverse=True
    )
    return matches


def run():
    keyword = input("Target yang dicari: ").strip()
    results = match_targets(keyword)

    print("\\n=== PAD SE AI TARGET MATCHER ===")
    print("Hasil cocok:", len(results))

    for i, item in enumerate(results, 1):
        print(
            f"\\n{i}. {item['text']}"
            f" | Kemiripan: {item['similarity']}%"
            f" | Skor: {item['match_score']}%"
            f" | OCR: {item['confidence']:.1f}%"
            f" | {item['zone']}"
            f" | X={item['center_x']} Y={item['center_y']}"
        )

    if not results:
        print("Tidak ada target yang cukup meyakinkan.")

    return results


if __name__ == "__main__":
    run()
