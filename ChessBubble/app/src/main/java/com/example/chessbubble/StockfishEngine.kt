package com.example.chessbubble

import android.content.Context
import android.os.Handler
import android.os.Looper
import java.io.File
import java.util.concurrent.Executors

object StockfishEngine {
    private val executor = Executors.newSingleThreadExecutor()
    private val main = Handler(Looper.getMainLooper())

    fun analyze(context: Context, fen: String, depth: Int, callback: (String) -> Unit) {
        executor.execute {
            val result = try {
                require(fen.split(Regex("\\s+")).size >= 4) { "That FEN looks incomplete. Paste a full FEN position and try again." }
                val binary = File(context.filesDir, "stockfish")
                if (!binary.exists()) {
                    context.assets.open("engine/stockfish").use { input -> binary.outputStream().use(input::copyTo) }
                    binary.setExecutable(true, true)
                }
                val process = ProcessBuilder(binary.absolutePath)
                    .directory(context.filesDir)
                    .redirectErrorStream(true)
                    .start()
                val writer = process.outputStream.bufferedWriter()
                val reader = process.inputStream.bufferedReader()
                fun send(command: String) { writer.write(command); writer.newLine(); writer.flush() }
                send("uci")
                var line: String
                var ready = false
                while (true) {
                    line = reader.readLine() ?: break
                    if (line == "uciok") { ready = true; break }
                }
                check(ready) { "Stockfish did not start correctly." }
                send("isready")
                while (true) {
                    line = reader.readLine() ?: break
                    if (line == "readyok") break
                }
                send("setoption name Threads value 1")
                send("setoption name Hash value 64")
                send("position fen $fen")
                send("go depth $depth")
                var best = "No move returned"
                var score = ""
                var pv = ""
                while (true) {
                    line = reader.readLine() ?: break
                    if (line.startsWith("info ") && line.contains(" score ")) {
                        val scorePart = Regex("score (cp|mate) (-?\\d+)").find(line)
                        if (scorePart != null) {
                            val value = scorePart.groupValues[2].toIntOrNull() ?: 0
                            score = if (scorePart.groupValues[1] == "mate") "Mate in $value" else "Evaluation: %.2f".format(value / 100.0)
                        }
                        pv = Regex(" pv (.+)$").find(line)?.groupValues?.get(1).orEmpty()
                    }
                    if (line.startsWith("bestmove ")) {
                        best = line.split(" ").getOrNull(1) ?: best
                        break
                    }
                }
                send("quit")
                process.waitFor()
                "Stockfish analysis complete\n$score\nBest move: $best\nLine: ${pv.ifBlank { "—" }}"
            } catch (e: Exception) {
                "Engine error: ${e.message ?: "unknown error"}. Check the FEN and try again."
            }
            main.post { callback(result) }
        }
    }
}
