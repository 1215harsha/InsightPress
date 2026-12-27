from prophet import Prophet
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import tempfile
from sklearn.metrics import mean_absolute_percentage_error
from typing import Optional
try:
    from pmdarima import auto_arima
except Exception:  # pragma: no cover
    auto_arima = None
from sklearn.ensemble import GradientBoostingRegressor
from modules.forecast_metrics import format_error_rate

def _find_time_series_columns(df: pd.DataFrame, chart_plan=None):
    # 1) Try to get hints from chart_plan
    if chart_plan:
        for chart in chart_plan:
                try:
                    chart_type = str(chart.get('type', '')).lower()
                    cols = chart.get('columns', []) or []
                    if chart_type in ['line', 'area'] and len(cols) >= 2:
                        return cols[0], cols[1]
                except Exception:
                    continue

    # 2) Fallback heuristic: pick a datetime-like column and a numeric target
    date_candidates = []
    # Strongly prefer a column literally named 'date' if present
    if 'date' in df.columns:
        date_candidates.append('date')
    for col in df.columns:
        series = df[col]
        if pd.api.types.is_datetime64_any_dtype(series):
            date_candidates.append(col)
        else:
            # Try parsing a sample to datetime to see if it looks like dates
            # Try parsing to datetime in a tolerant way; avoid warnings
            parsed = pd.to_datetime(series, errors='coerce')
            # Accept only if a good portion is valid and unique enough
            if parsed.notna().mean() > 0.8 and parsed.nunique() > max(10, len(series) * 0.2):
                date_candidates.append(col)

    numeric_candidates = [c for c in df.select_dtypes(include=[np.number]).columns]
    # Prioritize common metric names if present
    priority_order = ['cases', 'deaths', 'value', 'count']
    prioritized = [c for c in priority_order if c in numeric_candidates]
    others = [c for c in numeric_candidates if c not in prioritized]
    numeric_candidates = prioritized + others

    # Prefer columns with variance and low missingness
    def _score_numeric(col: str) -> float:
        s = df[col].astype(float)
        missing_penalty = s.isna().mean()  # lower is better
        var = float(np.nanvar(s))
        return var - missing_penalty

    numeric_candidates = sorted(numeric_candidates, key=_score_numeric, reverse=True)

    if date_candidates and numeric_candidates:
        return date_candidates[0], numeric_candidates[0]

    return None, None


def forecast_series(
    df: pd.DataFrame,
    chart_plan=None,
    horizon_days: int = 90,
    date_col: Optional[str] = None,
    target_col: Optional[str] = None,
    method: str = 'prophet',  # 'prophet' | 'arima' | 'ml'
    treat_cumulative: Optional[bool] = None,
):
    """
    Auto-detect a time index and numeric target and fit a Prophet model.

    Returns a dict with keys:
      - plot: path to saved forecast plot image
      - mape: float, rounded
      - explanation: short text summary
      - summary: tail of forecast with yhat, yhat_lower, yhat_upper
      - date_column, target_column: chosen columns

    Backward-compatible keys also provided:
      - forecast_plot, forecast_summary
    """
    # Allow user override
    if not date_col or not target_col:
        date_col, target_col = _find_time_series_columns(df, chart_plan)
    if not date_col or not target_col:
        return None

    # Select relevant columns; do not drop rows for missing "y" yet, we will impute
    data = df[[date_col, target_col]].copy()
    data = data.rename(columns={date_col: "ds", target_col: "y"})
    data['ds'] = pd.to_datetime(data['ds'], errors='coerce')
    data = data.dropna(subset=['ds'])
    if data.empty:
        return None

    # Aggregate to one value per date if there are duplicates (e.g., county-level rows per day)
    if data.duplicated(subset=['ds']).any():
        data = (
            data.groupby('ds', as_index=False)
            ['y']
            .sum()
            .sort_values('ds')
        )
    else:
        # Sort by time to be safe
        data = data.sort_values('ds')

    # Reindex to continuous daily dates and impute missing values
    full_index = pd.date_range(start=data['ds'].min(), end=data['ds'].max(), freq='D')
    data = data.set_index('ds').sort_index()
    # Aggregate to daily by sum if multiple entries per day exist
    data = data.groupby(level=0).sum()
    data = data.reindex(full_index)

    # Decide imputation strategy: cumulative-like vs not
    imputation_method = 'linear'
    y_non_na = data['y'].dropna()
    if not y_non_na.empty:
        diffs = np.diff(y_non_na.values)
        non_decreasing_ratio = (diffs >= 0).mean() if len(diffs) > 0 else 0
        likely_cumulative = (
            non_decreasing_ratio >= 0.9 or
            target_col.lower() in ['cases', 'deaths', 'cumulative', 'count']
        )
        if likely_cumulative:
            imputation_method = 'forward_fill_cumulative'
            data['y'] = data['y'].ffill().bfill()
            # Enforce non-decreasing to stabilize cumulative series
            data['y'] = data['y'].cummax()
        else:
            imputation_method = 'time_interpolation'
            data['y'] = data['y'].interpolate(method='time')
            data['y'] = data['y'].bfill().ffill()
    else:
        # If all missing, cannot reasonably impute
        return None

    # If cumulative, model daily increments instead for stability
    if likely_cumulative:
        cumulative_series = data['y'].copy()
        daily_series = cumulative_series.diff().fillna(0.0)
        # Remove negative corrections
        daily_series = daily_series.clip(lower=0.0)
        # Optional light smoothing to reduce reporting noise
        daily_series = daily_series.rolling(window=3, min_periods=1).mean()

        if method == 'arima' and auto_arima is not None:
            # Fit ARIMA on daily increments
            y_train = daily_series.values
            model_arima = auto_arima(
                y_train,
                seasonal=False,
                suppress_warnings=True,
                stepwise=True,
                error_action='ignore',
                maxiter=20,
            )
            # In-sample fitted values
            try:
                yhat_fit = model_arima.predict_in_sample()
            except Exception:
                yhat_fit = model_arima.predict_in_sample(start=0, end=len(y_train)-1)
            # Future forecast
            yhat_future = model_arima.predict(n_periods=horizon_days)
            # clip negatives
            yhat_future = np.clip(yhat_future, a_min=0.0, a_max=None)
            # Build forecast frame aligned to future dates
            future_dates = pd.date_range(start=data.index.max() + pd.Timedelta(days=1), periods=horizon_days, freq='D')
            fit_df = pd.DataFrame({'ds': daily_series.index, 'yhat': np.clip(yhat_fit, a_min=0.0, a_max=None)})
            fut_df = pd.DataFrame({'ds': future_dates, 'yhat': yhat_future})
            forecast = pd.concat([fit_df, fut_df], ignore_index=True)
        elif method == 'ml':
            # Gradient Boosting Regressor on lags and calendar features
            series = daily_series.astype(float)
            lags = 14
            idx = series.index
            df_feat = pd.DataFrame({'y': series.values}, index=idx)
            for k in range(1, lags + 1):
                df_feat[f'lag_{k}'] = df_feat['y'].shift(k)
            df_feat['roll7'] = df_feat['y'].rolling(7).mean()
            df_feat['roll14'] = df_feat['y'].rolling(14).mean()
            df_feat['dow_sin'] = np.sin(2 * np.pi * df_feat.index.dayofweek / 7)
            df_feat['dow_cos'] = np.cos(2 * np.pi * df_feat.index.dayofweek / 7)
            train = df_feat.dropna()
            X = train.drop(columns=['y']).values
            y = train['y'].values
            if len(train) < 30:
                # Not enough data for ML; fallback to naive last-7 avg
                future_dates = pd.date_range(start=data.index.max() + pd.Timedelta(days=1), periods=horizon_days, freq='D')
                yhat_future = np.full(horizon_days, fill_value=float(series.tail(7).mean()) if len(series) else 0.0)
                forecast = pd.DataFrame({'ds': future_dates, 'yhat': yhat_future})
            else:
                model_ml = GradientBoostingRegressor(random_state=42)
                model_ml.fit(X, y)

                # Recursive forecasting
                hist = df_feat.iloc[-lags:].copy()
                preds = []
                future_idx = [data.index.max() + pd.Timedelta(days=i) for i in range(1, horizon_days + 1)]
                last_known = df_feat.copy()
                for step, ds in enumerate(future_idx, start=1):
                    row = {}
                    for k in range(1, lags + 1):
                        val = last_known['y'].iloc[-k] if len(last_known) >= k else 0.0
                        row[f'lag_{k}'] = val
                    y_series = last_known['y']
                    row['roll7'] = y_series.rolling(7).mean().iloc[-1]
                    row['roll14'] = y_series.rolling(14).mean().iloc[-1]
                    dow = ds.dayofweek
                    row['dow_sin'] = np.sin(2 * np.pi * dow / 7)
                    row['dow_cos'] = np.cos(2 * np.pi * dow / 7)
                    xrow = np.array([row[f'lag_{k}'] for k in range(1, lags + 1)] + [row['roll7'], row['roll14'], row['dow_sin'], row['dow_cos']]).reshape(1, -1)
                    yhat = float(model_ml.predict(xrow)[0])
                    if yhat < 0:
                        yhat = 0.0
                    preds.append(yhat)
                    # append to last_known
                    last_known = pd.concat([last_known, pd.DataFrame({'y': [yhat]}, index=[ds])])
                # In-sample fitted values
                yhat_fit = model_ml.predict(X)
                fit_df = pd.DataFrame({'ds': train.index, 'yhat': np.clip(yhat_fit, a_min=0.0, a_max=None)})
                fut_df = pd.DataFrame({'ds': future_idx, 'yhat': preds})
                forecast = pd.concat([fit_df, fut_df], ignore_index=True)
        else:
            # Prophet on log1p(daily)
            train_df = daily_series.reset_index()
            train_df.columns = ['ds', 'y']
            train_df['y'] = np.log1p(train_df['y'].astype(float))
            model = Prophet(
                daily_seasonality=True,
                weekly_seasonality=True,
                yearly_seasonality=True,
                changepoint_prior_scale=0.05,
                seasonality_mode='additive',
                seasonality_prior_scale=10.0,
            )
            model.fit(train_df)
            future = model.make_future_dataframe(periods=horizon_days)
            forecast = model.predict(future)
            # invert log transform
            forecast['yhat'] = np.expm1(forecast['yhat'])

        # Reconstruct cumulative forecast path (clip negatives to zero)
        forecast_daily = forecast[['ds', 'yhat']].copy()
        forecast_daily['yhat'] = forecast_daily['yhat'].clip(lower=0.0)
        # Naive fallback if predictions are near-zero: use last 7-day avg increment
        tail_mean = float(daily_series.tail(7).mean()) if len(daily_series) > 0 else 0.0
        if np.allclose(forecast_daily['yhat'].tail(horizon_days).values, 0.0, atol=1e-6) and tail_mean > 0.0:
            forecast_daily.loc[forecast_daily['ds'] > cumulative_series.index.max(), 'yhat'] = tail_mean
        last_cum = float(cumulative_series.iloc[-1])
        future_mask = forecast_daily['ds'] > cumulative_series.index[-1]
        cum_future = last_cum + np.cumsum(forecast_daily.loc[future_mask, 'yhat'].values)
        # Keep for summary if needed (not plotted)
        cumulative_forecast_tail = cum_future[-10:] if len(cum_future) >= 10 else cum_future
    else:
        data = data.reset_index().rename(columns={'index': 'ds'})
        data = data.dropna(subset=['y'])
        if data.empty:
            return None
        if method == 'arima' and auto_arima is not None:
            # Fit ARIMA on the level
            series = data.set_index('ds')['y']
            model_arima = auto_arima(
                series.values,
                seasonal=False,
                suppress_warnings=True,
                stepwise=True,
                error_action='ignore',
                maxiter=20,
            )
            # In-sample fitted values
            try:
                yhat_fit = model_arima.predict_in_sample()
            except Exception:
                yhat_fit = model_arima.predict_in_sample(start=0, end=len(series.values)-1)
            yhat_future = model_arima.predict(n_periods=horizon_days)
            future_dates = pd.date_range(start=series.index.max() + pd.Timedelta(days=1), periods=horizon_days, freq='D')
            fit_df = pd.DataFrame({'ds': list(series.index), 'yhat': list(yhat_fit)})
            fut_df = pd.DataFrame({'ds': list(future_dates), 'yhat': list(yhat_future)})
            forecast = pd.concat([fit_df, fut_df], ignore_index=True)
        elif method == 'ml':
            # ML on level with lags
            series = data.set_index('ds')['y'].astype(float)
            lags = 14
            idx = series.index
            df_feat = pd.DataFrame({'y': series.values}, index=idx)
            for k in range(1, lags + 1):
                df_feat[f'lag_{k}'] = df_feat['y'].shift(k)
            df_feat['roll7'] = df_feat['y'].rolling(7).mean()
            df_feat['roll14'] = df_feat['y'].rolling(14).mean()
            df_feat['dow_sin'] = np.sin(2 * np.pi * df_feat.index.dayofweek / 7)
            df_feat['dow_cos'] = np.cos(2 * np.pi * df_feat.index.dayofweek / 7)
            train = df_feat.dropna()
            X = train.drop(columns=['y']).values
            y = train['y'].values
            if len(train) < 30:
                future_dates = pd.date_range(start=series.index.max() + pd.Timedelta(days=1), periods=horizon_days, freq='D')
                yhat_future = np.full(horizon_days, fill_value=float(series.tail(7).mean()) if len(series) else 0.0)
                forecast = pd.DataFrame({'ds': future_dates, 'yhat': yhat_future})
            else:
                model_ml = GradientBoostingRegressor(random_state=42)
                model_ml.fit(X, y)
                preds = []
                last_known = df_feat.copy()
                future_idx = [series.index.max() + pd.Timedelta(days=i) for i in range(1, horizon_days + 1)]
                for ds in future_idx:
                    row = {}
                    for k in range(1, lags + 1):
                        val = last_known['y'].iloc[-k] if len(last_known) >= k else 0.0
                        row[f'lag_{k}'] = val
                    y_series = last_known['y']
                    row['roll7'] = y_series.rolling(7).mean().iloc[-1]
                    row['roll14'] = y_series.rolling(14).mean().iloc[-1]
                    dow = ds.dayofweek
                    row['dow_sin'] = np.sin(2 * np.pi * dow / 7)
                    row['dow_cos'] = np.cos(2 * np.pi * dow / 7)
                    xrow = np.array([row[f'lag_{k}'] for k in range(1, lags + 1)] + [row['roll7'], row['roll14'], row['dow_sin'], row['dow_cos']]).reshape(1, -1)
                    yhat = float(model_ml.predict(xrow)[0])
                    preds.append(max(yhat, 0.0))
                    last_known = pd.concat([last_known, pd.DataFrame({'y': [yhat]}, index=[ds])])
                # In-sample fitted values
                yhat_fit = model_ml.predict(X)
                fit_df = pd.DataFrame({'ds': list(train.index), 'yhat': list(yhat_fit)})
                fut_df = pd.DataFrame({'ds': future_idx, 'yhat': preds})
                forecast = pd.concat([fit_df, fut_df], ignore_index=True)
        else:
            model = Prophet(daily_seasonality=True, weekly_seasonality=True, yearly_seasonality=True)
            model.fit(data)
            future = model.make_future_dataframe(periods=horizon_days)
            forecast = model.predict(future)

    # Plot
    # For ARIMA/ML, draw matplotlib lines. For Prophet, use its plot().
    if method in ['arima', 'ml'] and likely_cumulative:
        # Plot cumulative history and future path
        fig, ax = plt.subplots()
        cumulative_series.plot(ax=ax, label='History')
        future_dates = forecast['ds'][forecast['ds'] > cumulative_series.index.max()]
        ax.plot(future_dates, cum_future, label='Forecast', linestyle='--')
        # Ensure the axis includes future horizon
        x_min = cumulative_series.index.min()
        x_max = future_dates.max() if len(future_dates) else cumulative_series.index.max()
        ax.set_xlim([x_min, x_max])
        ax.relim(); ax.autoscale_view()
        ax.legend()
    elif method in ['arima', 'ml'] and not likely_cumulative:
        fig, ax = plt.subplots()
        hist = data.set_index('ds')['y']
        hist.plot(ax=ax, label='History')
        fut = forecast[forecast['ds'] > hist.index.max()]
        ax.plot(fut['ds'], fut['yhat'], label='Forecast', linestyle='--')
        # Ensure x-axis spans history + future
        x_min = hist.index.min()
        x_max = fut['ds'].max() if len(fut) else hist.index.max()
        ax.set_xlim([x_min, x_max])
        ax.relim(); ax.autoscale_view()
        ax.legend()
    else:
        fig = model.plot(forecast)
    plot_path = tempfile.mktemp(suffix=".png")
    fig.savefig(plot_path)
    plt.close(fig)

    # Compute MAPE on in-sample period
    # Align y_true and y_pred on overlapping dates
    if likely_cumulative:
        # Compare daily actual vs predicted
        actual_daily = daily_series.reset_index()
        actual_daily.columns = ['ds', 'y']
        merged = pd.merge(
            actual_daily[['ds', 'y']],
            forecast[['ds', 'yhat']],
            on='ds',
            how='inner'
        )
    else:
        merged = pd.merge(
            data[['ds', 'y']],
            forecast[['ds', 'yhat']],
            on='ds',
            how='inner'
        )
    if len(merged) >= 5 and merged['y'].abs().sum() > 0:
        y_true = merged['y'].values.astype(float)
        y_pred = merged['yhat'].values.astype(float)
        # Zero-safe MAPE: ignore near-zero actuals
        eps = max(1e-6, 0.01 * (np.nanmedian(np.abs(y_true)) if np.isfinite(np.nanmedian(np.abs(y_true))) else 1.0))
        valid = np.abs(y_true) > eps
        if valid.sum() >= 5:
            mape = float(np.mean(np.abs((y_true[valid] - y_pred[valid]) / y_true[valid])))
        else:
            mape = float('nan')
        # SMAPE as robust alternative
        smape = float(np.mean(2.0 * np.abs(y_pred - y_true) / (np.abs(y_true) + np.abs(y_pred) + eps)))
    else:
        mape = float('nan')
        smape = float('nan')

    # For ARIMA, provide a compatible summary
    if 'yhat_lower' in forecast.columns:
        summary = forecast[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].tail(10).to_dict()
    else:
        summary = forecast[['ds', 'yhat']].tail(10).to_dict()
    if likely_cumulative:
        predictions = pd.DataFrame({'date': forecast_daily.loc[future_mask, 'ds'], 'prediction': cum_future})
    else:
        predictions = forecast.loc[forecast['ds'] > data['ds'].max(), ['ds', 'yhat']].rename(
            columns={'ds': 'date', 'yhat': 'prediction'}
        )
    explanation = (
        f"Forecast of {target_col} over {date_col}. In-sample MAPE: {format_error_rate(mape)}. "
        f"In-sample SMAPE: {format_error_rate(smape)}. "
        f"Imputation: {imputation_method}. Method: {(method.upper() if method != 'ml' else 'ML-GBR') if method else 'PROPHET'}. Horizon: {horizon_days} days."
    )

    # Standard keys plus backward-compatible ones
    result = {
        'plot': plot_path,
        'mape': mape,
        'explanation': explanation,
        'summary': summary,
        'predictions': predictions,
        'date_column': date_col,
        'target_column': target_col,
        'smape': smape,
        'imputation': imputation_method,
        'forecast_plot': plot_path,
        'forecast_summary': summary,
        'method': method.upper() if method else 'PROPHET',
    }
    return result
