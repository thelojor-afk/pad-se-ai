import shutil
import chess
import chess.engine


def find_stockfish():
    return shutil.which("stockfish")


def analyze_position(fen=None, depth=12):
    engine_path = find_stockfish()

    if not engine_path:
        return {"error": "Stockfish belum ditemukan. Instal dengan: pkg install stockfish"}

    try:
        board = chess.Board(fen) if fen else chess.Board()

        if not board.is_valid():
            return {"error": "Posisi FEN tidak valid."}

        with chess.engine.SimpleEngine.popen_uci(engine_path) as engine:
            engine.configure({"Threads": 1, "Hash": 32})

            info = engine.analyse(
                board,
                chess.engine.Limit(depth=depth)
            )

            best_move = info.get("pv", [None])[0]
            score = info["score"].pov(board.turn)
            pv = info.get("pv", [])

            if score.is_mate():
                evaluation = f"Mate dalam {score.mate()} langkah"
            else:
                evaluation = f"{score.score() / 100:.2f} pion"

            variation_board = board.copy()
            variation = []

            for move in pv[:8]:
                variation.append(variation_board.san(move))
                variation_board.push(move)

            return {
                "fen": board.fen(),
                "best_move": board.san(best_move) if best_move else None,
                "evaluation": evaluation,
                "depth": info.get("depth"),
                "variation": variation,
                "turn": "Putih" if board.turn else "Hitam",
            }

    except ValueError as error:
        return {"error": f"FEN tidak dapat dibaca: {error}"}
    except Exception as error:
        return {"error": f"Analisis gagal: {error}"}


def run():
    print("\n=== PAD SE AI CHESS ENGINE ===")
    print("Masukkan FEN atau tekan Enter untuk posisi awal.")
    fen = input("FEN: ").strip() or None

    result = analyze_position(fen)

    if result.get("error"):
        print(result["error"])
        return

    print("\nGiliran:", result["turn"])
    print("Langkah terbaik:", result["best_move"])
    print("Evaluasi:", result["evaluation"])
    print("Kedalaman:", result["depth"])
    print("Variasi:", " ".join(result["variation"]))


if __name__ == "__main__":
    run()
