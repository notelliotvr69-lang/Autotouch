package com.example.chessbubble

import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme {
                Surface(Modifier.fillMaxSize()) {
                    Column(Modifier.padding(24.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
                        Text("♟ Chess Bubble", style = MaterialTheme.typography.headlineMedium)
                        Text("A floating chess analysis panel for offline practice, post-game review, and staged video demos.")
                        Button(onClick = {
                            if (!Settings.canDrawOverlays(this@MainActivity)) {
                                startActivity(Intent(
                                    Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                                    Uri.parse("package:$packageName")
                                ))
                            } else {
                                startService(Intent(this@MainActivity, OverlayService::class.java))
                                finish()
                            }
                        }) { Text("Launch floating bubble") }
                        Text("Allow “Display over other apps” when Android asks, then return and tap Launch.")
                        Text("This build is a UI shell. Chess position entry and engine analysis are the next development steps.")
                    }
                }
            }
        }
    }
}
