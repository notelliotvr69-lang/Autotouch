package com.example.chessbubble

import android.app.Service
import android.content.Intent
import android.graphics.PixelFormat
import android.os.IBinder
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView

class OverlayService : Service() {
    private lateinit var windowManager: WindowManager
    private var bubble: View? = null
    private var panel: View? = null

    private fun layoutParams(width: Int, height: Int) = WindowManager.LayoutParams(
        width, height,
        WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
        WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
        PixelFormat.TRANSLUCENT
    ).apply {
        gravity = Gravity.TOP or Gravity.END
        x = 18
        y = 260
    }

    override fun onCreate() {
        super.onCreate()
        windowManager = getSystemService(WINDOW_SERVICE) as WindowManager
        showBubble()
    }

    private fun showBubble() {
        if (bubble != null) return
        val button = Button(this).apply {
            text = "♟"
            textSize = 22f
            setOnClickListener { togglePanel() }
            setOnTouchListener(object : View.OnTouchListener {
                private var downX = 0f
                private var downY = 0f
                private var startX = 0
                private var startY = 0
                override fun onTouch(view: View, event: MotionEvent): Boolean {
                    val params = view.layoutParams as WindowManager.LayoutParams
                    when (event.action) {
                        MotionEvent.ACTION_DOWN -> {
                            downX = event.rawX
                            downY = event.rawY
                            startX = params.x
                            startY = params.y
                            return false
                        }
                        MotionEvent.ACTION_MOVE -> {
                            params.x = startX + (downX - event.rawX).toInt()
                            params.y = startY + (event.rawY - downY).toInt()
                            windowManager.updateViewLayout(view, params)
                            return true
                        }
                    }
                    return false
                }
            })
        }
        bubble = button
        windowManager.addView(button, layoutParams(64, 64))
    }

    private fun togglePanel() {
        panel?.let {
            windowManager.removeView(it)
            panel = null
            return
        }

        val content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(22, 18, 22, 18)
            setBackgroundColor(0xFF20242B.toInt())
        }
        content.addView(TextView(this).apply {
            text = "CHESS BUBBLE  •  PRACTICE"
            textSize = 16f
            setTextColor(0xFFFFFFFF.toInt())
        })
        content.addView(TextView(this).apply {
            text = "\nOffline practice panel.\n\nStockfish analysis is available in the main app. Open it to enter a FEN position and analyze it locally."
            textSize = 14f
            setTextColor(0xFFE5E7EB.toInt())
        })
        content.addView(Button(this).apply {
            text = "Open chess analysis"
            setOnClickListener {
                val launch = packageManager.getLaunchIntentForPackage(packageName)
                launch?.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                if (launch != null) startActivity(launch)
            }
        })
        content.addView(Button(this).apply {
            text = "Minimize"
            setOnClickListener {
                panel?.let { windowManager.removeView(it) }
                panel = null
            }
        })
        content.addView(Button(this).apply {
            text = "Close bubble"
            setOnClickListener { stopSelf() }
        })
        panel = content
        windowManager.addView(content, layoutParams(300, 340))
    }

    override fun onDestroy() {
        panel?.let { windowManager.removeView(it) }
        bubble?.let { windowManager.removeView(it) }
        panel = null
        bubble = null
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null
}
