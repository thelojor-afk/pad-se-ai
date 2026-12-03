from skills.target_matcher import match_targets


def find_target(keyword):
    matches = match_targets(keyword)

    if not matches:
        print(f"Target '{keyword}' tidak ditemukan.")
        return []

    print(f"\\nTarget ditemukan: {len(matches)}")

    for index, item in enumerate(matches, 1):
        print(
            f"{index}. {item['text']} "
            f"| X:{item['center_x']} Y:{item['center_y']} "
            f"| Skor:{item['match_score']}%"
        )

    return matches


def run():
    keyword = input("Tulisan yang dicari: ").strip()
    if keyword:
        find_target(keyword)


if __name__ == "__main__":
    run()
