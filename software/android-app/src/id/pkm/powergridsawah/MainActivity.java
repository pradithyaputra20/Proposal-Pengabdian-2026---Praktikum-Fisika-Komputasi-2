package id.pkm.powergridsawah;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Context;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.NetworkRequest;
import android.os.Build;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.TextView;

public class MainActivity extends Activity {

    private static final String ASSET_URL = "file:///android_asset/dashboard.html";
    private FrameLayout rootContainer;
    private WebView webView;
    private Api23WifiBinder wifiBinder;
    private boolean forceSoftwareLayer = false;
    private int recoveryAttempts = 0;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        rootContainer = new FrameLayout(this);
        rootContainer.setBackgroundColor(Color.parseColor("#F4F6F9"));
        if (Build.VERSION.SDK_INT < 30) {
            rootContainer.setFitsSystemWindows(true);
        }
        setContentView(rootContainer);

        if (Build.VERSION.SDK_INT >= 30) {
            Api30SystemBars.applyWindowInsetsPadding(rootContainer);
        }
        applySystemBarColorsSafely();
        if (Build.VERSION.SDK_INT >= 23) {
            wifiBinder = new Api23WifiBinder(getApplicationContext());
            wifiBinder.register();
        }
        mountWebViewSafely(savedInstanceState);
    }

    @SuppressWarnings("deprecation")
    private void applySystemBarColorsSafely() {
        try {
            Window window = getWindow();
            if (window == null) {
                return;
            }
            if (Build.VERSION.SDK_INT >= 21) {
                window.addFlags(WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS);
                window.setStatusBarColor(Color.parseColor("#FFCB05"));
                window.setNavigationBarColor(Color.parseColor("#FFCB05"));
            }
            if (Build.VERSION.SDK_INT >= 30) {
                rootContainer.post(new Runnable() {
                    @Override
                    public void run() {
                        Api30SystemBars.applyLightAppearance(getWindow());
                    }
                });
            } else if (Build.VERSION.SDK_INT >= 23) {
                View decor = window.getDecorView();
                if (decor != null) {
                    int flags = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;
                    if (Build.VERSION.SDK_INT >= 26) {
                        flags |= View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
                    }
                    decor.setSystemUiVisibility(flags);
                }
            }
        } catch (Throwable ignored) {
            // OEM ROMs may restrict system bar styling; never crash launch.
        }
    }

    private void mountWebViewSafely(Bundle savedInstanceState) {
        try {
            initWebView(false, savedInstanceState);
        } catch (Throwable firstErr) {
            try {
                forceSoftwareLayer = true;
                initWebView(true, null);
            } catch (Throwable fatalErr) {
                showFallbackMessage(
                        "Komponen Android System WebView tidak tersedia atau dinonaktifkan di perangkat ini.\n\n"
                                + "Silakan aktifkan/update 'Android System WebView' di Play Store lalu buka ulang aplikasi.\n\n"
                                + "Detail: " + fatalErr.getClass().getSimpleName()
                );
            }
        }
    }

    @SuppressLint("SetJavaScriptEnabled")
    private void initWebView(boolean useSoftwareLayer, Bundle savedInstanceState) {
        if (webView != null) {
            rootContainer.removeView(webView);
            try {
                webView.destroy();
            } catch (Throwable ignored) {
            }
            webView = null;
        }

        WebView wv = new WebView(this);
        wv.setBackgroundColor(Color.parseColor("#F4F6F9"));
        wv.setOverScrollMode(View.OVER_SCROLL_NEVER);
        wv.setVerticalScrollBarEnabled(false);
        wv.setHorizontalScrollBarEnabled(false);

        if (useSoftwareLayer || forceSoftwareLayer) {
            wv.setLayerType(View.LAYER_TYPE_SOFTWARE, null);
        } else {
            wv.setLayerType(View.LAYER_TYPE_NONE, null);
        }

        WebSettings settings = wv.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(true);
        settings.setAllowContentAccess(true);
        settings.setBuiltInZoomControls(false);
        settings.setDisplayZoomControls(false);
        settings.setSupportZoom(false);
        settings.setUseWideViewPort(true);
        settings.setLoadWithOverviewMode(true);
        settings.setCacheMode(WebSettings.LOAD_DEFAULT);
        try {
            settings.setMediaPlaybackRequiresUserGesture(false);
        } catch (Throwable ignored) {
        }
        if (Build.VERSION.SDK_INT >= 21) {
            settings.setMixedContentMode(WebSettings.MIXED_CONTENT_COMPATIBILITY_MODE);
        }

        wv.setWebViewClient(createSafeWebViewClient());
        wv.setWebChromeClient(new WebChromeClient());

        rootContainer.removeAllViews();
        rootContainer.addView(wv, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT
        ));
        webView = wv;

        if (savedInstanceState != null && !useSoftwareLayer) {
            wv.restoreState(savedInstanceState);
        } else {
            wv.loadUrl(ASSET_URL);
        }
    }

    private void recoverInSoftwareMode() {
        recoveryAttempts += 1;
        if (recoveryAttempts > 1) {
            showFallbackMessage(
                    "Tampilan grafis WebView terhenti di perangkat ini.\n\n"
                            + "Silakan perbarui 'Android System WebView' dari Play Store lalu buka ulang aplikasi."
            );
            return;
        }
        forceSoftwareLayer = true;
        rootContainer.post(new Runnable() {
            @Override
            public void run() {
                try {
                    initWebView(true, null);
                } catch (Throwable err) {
                    showFallbackMessage("Gagal memulihkan tampilan WebView: " + err.getMessage());
                }
            }
        });
    }

    private void showFallbackMessage(String message) {
        rootContainer.removeAllViews();
        TextView tv = new TextView(this);
        tv.setText(message);
        tv.setTextColor(Color.parseColor("#102033"));
        tv.setTextSize(15f);
        tv.setGravity(Gravity.CENTER_VERTICAL);
        int pad = (int) (24 * getResources().getDisplayMetrics().density);
        tv.setPadding(pad, pad, pad, pad);
        rootContainer.addView(tv, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT
        ));
    }

    private WebViewClient createSafeWebViewClient() {
        if (Build.VERSION.SDK_INT >= 26) {
            return new Api26WebViewClient();
        }
        if (Build.VERSION.SDK_INT >= 23) {
            return new Api23WebViewClient();
        }
        return new BaseWebViewClient();
    }

    private class BaseWebViewClient extends WebViewClient {
        @Override
        @SuppressWarnings("deprecation")
        public void onReceivedError(WebView view, int errorCode, String description, String failingUrl) {
            // Keep local asset UI active if optional ESP32 HTTP polling fails.
        }
    }

    private class Api23WebViewClient extends BaseWebViewClient {
        @Override
        public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
            // Keep local asset UI active if optional ESP32 HTTP polling fails.
        }
    }

    private class Api26WebViewClient extends Api23WebViewClient {
        @Override
        public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
            if (view != null) {
                try {
                    rootContainer.removeView(view);
                    view.destroy();
                } catch (Throwable ignored) {
                }
                if (view == webView) {
                    webView = null;
                }
            }
            recoverInSoftwareMode();
            return true;
        }
    }

    private static final class Api30SystemBars {
        private Api30SystemBars() {
        }

        static void applyWindowInsetsPadding(View target) {
            if (target == null || Build.VERSION.SDK_INT < 30) {
                return;
            }
            try {
                target.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener() {
                    @Override
                    public WindowInsets onApplyWindowInsets(View v, WindowInsets windowInsets) {
                        try {
                            Insets insets = windowInsets.getInsets(
                                    WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout()
                            );
                            v.setPadding(insets.left, insets.top, insets.right, insets.bottom);
                        } catch (Throwable ignored) {
                        }
                        return windowInsets;
                    }
                });
                target.requestApplyInsets();
            } catch (Throwable ignored) {
            }
        }

        static void applyLightAppearance(Window window) {
            if (window == null || Build.VERSION.SDK_INT < 30) {
                return;
            }
            try {
                WindowInsetsController controller = window.getInsetsController();
                if (controller != null) {
                    int mask = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS
                            | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
                    controller.setSystemBarsAppearance(mask, mask);
                }
            } catch (Throwable ignored) {
            }
        }
    }

    private static final class Api23WifiBinder {
        private final ConnectivityManager cm;
        private ConnectivityManager.NetworkCallback callback;
        private Network boundNetwork;

        Api23WifiBinder(Context context) {
            ConnectivityManager mgr = null;
            try {
                mgr = (ConnectivityManager) context.getSystemService(Context.CONNECTIVITY_SERVICE);
            } catch (Throwable ignored) {
            }
            this.cm = mgr;
        }

        void register() {
            if (cm == null || Build.VERSION.SDK_INT < 23) {
                return;
            }
            try {
                NetworkRequest request = new NetworkRequest.Builder()
                        .addTransportType(NetworkCapabilities.TRANSPORT_WIFI)
                        .removeCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
                        .build();
                callback = new ConnectivityManager.NetworkCallback() {
                    @Override
                    public void onAvailable(Network network) {
                        boundNetwork = network;
                        bindSafely(network);
                    }

                    @Override
                    public void onLost(Network network) {
                        if (boundNetwork == null || boundNetwork.equals(network)) {
                            boundNetwork = null;
                            bindSafely(null);
                        }
                    }
                };
                cm.registerNetworkCallback(request, callback);
            } catch (Throwable ignored) {
                callback = null;
            }
        }

        private void bindSafely(Network network) {
            if (cm == null || Build.VERSION.SDK_INT < 23) {
                return;
            }
            try {
                cm.bindProcessToNetwork(network);
            } catch (Throwable ignored) {
            }
        }

        void unbind() {
            if (cm == null || Build.VERSION.SDK_INT < 23) {
                return;
            }
            try {
                if (callback != null) {
                    cm.unregisterNetworkCallback(callback);
                    callback = null;
                }
            } catch (Throwable ignored) {
            }
            boundNetwork = null;
            bindSafely(null);
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (webView != null) {
            webView.onResume();
        }
    }

    @Override
    protected void onPause() {
        if (webView != null) {
            webView.onPause();
        }
        super.onPause();
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        if (webView != null) {
            webView.saveState(outState);
        }
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        if (wifiBinder != null) {
            wifiBinder.unbind();
            wifiBinder = null;
        }
        if (webView != null) {
            try {
                rootContainer.removeView(webView);
                webView.destroy();
            } catch (Throwable ignored) {
            }
            webView = null;
        }
        super.onDestroy();
    }
}
