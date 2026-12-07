package com.example.chessbubble

import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private const val START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme(colorScheme = darkColorScheme()) {
                ChessPracticeScreen(
                    onLaunchBubble = {
                        if (!Settings.canDrawOverlays(this)) {
                            startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
                        } else {
                            startService(Intent(this, OverlayService::class.java))
                        }
                    }
                )
            }
        }
    }
}

@Composable
private fun ChessPracticeScreen(onLaunchBubble: () -> Unit) {
    var fen by remember { mutableStateOf(START_FEN) }
    var analysis by remember { mutableStateOf("Ready. Load a position and tap Analyze.") }
    var busy by remember { mutableStateOf(false) }
    var depth by remember { mutableStateOf("12") }
    val context = androidx.compose.ui.platform.LocalContext.current

    Surface(Modifier.fillMaxSize(), color = Color(0xFF10141B)) {
        Column(
            Modifier.fillMaxSize().padding(16.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("♟ CHESS BUBBLE", color = Color.White, fontSize = 22.sp, fontWeight = FontWeight.Bold)
                    Text("Offline practice • position analysis", color = Color(0xFF9CA3AF), fontSize = 13.sp)
                }
                TextButton(onClick = onLaunchBubble) { Text("Floating bubble") }
            }

            ChessBoard(fen = fen)

            OutlinedTextField(
                value = fen,
                onValueChange = { fen = it },
                modifier = Modifier.fillMaxWidth(),
                label = { Text("Position (FEN)") },
                minLines = 2,
                keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.None),
                colors = OutlinedTextFieldDefaults.colors(
                    focusedTextColor = Color.White, unfocusedTextColor = Color.White,
                    focusedBorderColor = Color(0xFF8BC6A0), unfocusedBorderColor = Color(0xFF596273)
                )
            )

            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                OutlinedTextField(
                    value = depth,
                    onValueChange = { depth = it.filter(Char::isDigit).take(2) },
                    modifier = Modifier.width(104.dp),
                    label = { Text("Depth") },
                    singleLine = true
                )
                Button(
                    onClick = {
                        if (busy) return@Button
                        val d = depth.toIntOrNull()?.coerceIn(1, 20) ?: 12
                        busy = true
                        analysis = "Starting Stockfish…"
                        StockfishEngine.analyze(context, fen.trim(), d) { result ->
                            analysis = result
                            busy = false
                        }
                    },
                    enabled = !busy && fen.isNotBlank(),
                    modifier = Modifier.weight(1f)
                ) { Text(if (busy) "Analyzing…" else "Analyze position") }
                OutlinedButton(onClick = { fen = START_FEN; analysis = "Starting position loaded." }) { Text("Reset") }
            }

            Card(
                Modifier.fillMaxWidth(),
                colors = CardDefaults.cardColors(containerColor = Color(0xFF202833)),
                shape = RoundedCornerShape(14.dp)
            ) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text("ENGINE ANALYSIS", color = Color(0xFF9ED6B1), fontWeight = FontWeight.Bold, fontSize = 12.sp)
                    Text(analysis, color = Color.White, fontSize = 14.sp)
                }
            }
            Text(
                "For offline study, puzzles, and post-game review. Not designed to provide concealed assistance during live games.",
                color = Color(0xFF8B95A5), fontSize = 11.sp
            )
        }
    }
}

@Composable
private fun ChessBoard(fen: String) {
    val pieces = remember(fen) { parseBoard(fen) }
    Column(Modifier.fillMaxWidth().aspectRatio(1f).padding(2.dp)) {
        for (row in 0..7) {
            Row(Modifier.weight(1f)) {
                for (col in 0..7) {
                    val light = (row + col) % 2 == 0
                    Box(
                        Modifier.weight(1f).fillMaxHeight()
                            .background(if (light) Color(0xFFE8DCC5) else Color(0xFF78936F)),
                        contentAlignment = Alignment.Center
                    ) {
                        val piece = pieces.getOrNull(row * 8 + col) ?: ""
                        Text(piece, fontSize = 31.sp, color = if (piece in listOf("♔","♕","♖","♗","♘","♙")) Color(0xFFFDFCF8) else Color(0xFF171A20))
                    }
                }
            }
        }
    }
}

private fun parseBoard(fen: String): List<String> {
    val placement = fen.trim().split(Regex("\\s+")).firstOrNull() ?: return emptyList()
    val result = mutableListOf<String>()
    val glyphs = mapOf(
        'K' to "♔", 'Q' to "♕", 'R' to "♖", 'B' to "♗", 'N' to "♘", 'P' to "♙",
        'k' to "♚", 'q' to "♛", 'r' to "♜", 'b' to "♝", 'n' to "♞", 'p' to "♟"
    )
    placement.split('/').forEach { rank ->
        rank.forEach { c ->
            if (c.isDigit()) repeat(c.digitToInt()) { result.add("") }
            else result.add(glyphs[c] ?: "")
        }
    }
    return result.take(64)
}
