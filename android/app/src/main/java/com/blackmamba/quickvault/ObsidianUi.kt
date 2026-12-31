package com.blackmamba.quickvault

import android.content.Context
import android.content.res.ColorStateList
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.RippleDrawable
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView

object ObsidianUi {
    val background = Color.rgb(12, 23, 20)
    val panel = Color.rgb(28, 46, 40)
    val key = Color.rgb(39, 63, 53)
    val accent = Color.rgb(78, 225, 171)
    val foreground = Color.rgb(235, 247, 240)
    val muted = Color.rgb(163, 192, 177)

    fun dp(c: Context, value: Int): Int = (value * c.resources.displayMetrics.density + .5f).toInt()
    fun rounded(color: Int, radius: Float): GradientDrawable = GradientDrawable().apply {
        setColor(color); cornerRadius = radius
    }
    fun column(c: Context) = LinearLayout(c).apply { orientation=LinearLayout.VERTICAL }
    fun row(c: Context) = LinearLayout(c).apply { orientation=LinearLayout.HORIZONTAL; gravity=Gravity.CENTER_VERTICAL }
    fun label(c: Context, text: String, size: Float=13f, color: Int=foreground) = TextView(c).apply {
        this.text=text; textSize=size; setTextColor(color); gravity=Gravity.CENTER_VERTICAL
    }
    fun button(c: Context, text: String, description: String=text, active: Boolean=false,
               height: Int=44, size: Float=17f, action: ()->Unit): Button = Button(c).apply {
        this.text=text; contentDescription=description
        setAllCaps(false); textSize=size; setSingleLine(true); ellipsize=android.text.TextUtils.TruncateAt.END
        setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL))
        setTextColor(if(active) ObsidianUi.background else ObsidianUi.foreground)
        minWidth=0; minimumWidth=0; minHeight=0; minimumHeight=0
        setPadding(dp(c,3),0,dp(c,3),0)
        background=RippleDrawable(ColorStateList.valueOf(0x447fffd4),rounded(if(active) accent else key,dp(c,9).toFloat()),null)
        layoutParams=LinearLayout.LayoutParams(0,dp(c,height),1f).apply { setMargins(dp(c,2),dp(c,2),dp(c,2),dp(c,2)) }
        setOnClickListener { action() }
    }
    fun full(c: Context, v: View, height: Int = LinearLayout.LayoutParams.WRAP_CONTENT) {
        v.layoutParams = LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT,
            if(height > 0) dp(c,height) else height).apply { setMargins(0,dp(c,3),0,dp(c,3)) }
    }
}
