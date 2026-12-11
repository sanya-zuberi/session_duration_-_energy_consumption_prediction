
import json, os, time
import numpy as np
import pandas as pd
from xgboost import XGBRegressor

class EVPredictor:
    """Predicts session duration and energy at the moment a customer plugs in."""
    VERSION = '1.0'

    def __init__(self, model_dir='.'):
        p = lambda f: os.path.join(model_dir, f)
        self.cols = json.load(open(p('feature_columns.json')))
        self.defaults = json.load(open(p('history_defaults.json')))
        self.m_dur, self.m_en = XGBRegressor(), XGBRegressor()
        self.m_dur.load_model(p('xgb_duration.json'))
        self.m_en.load_model(p('xgb_energy.json'))
        ch = pd.read_csv(p('charger_lookup.csv')).set_index('charger_id')
        self.chargers = ch[['charger_type', 'station_id', 'region']].to_dict('index')
        cs = pd.read_csv(p('customer_state.csv'), parse_dates=['last_session']).set_index('customer_id')
        self.customers = cs.to_dict('index')
        iv = pd.read_csv(p('prediction_intervals.csv')).set_index(['target', 'charger_type'])
        self.iv = iv.to_dict('index')

    def _row(self, req):
        if req.get('charger_id') not in self.chargers:
            raise ValueError('Unknown charger_id: %s' % req.get('charger_id'))
        ch = self.chargers[req['charger_id']]
        start = pd.Timestamp(req['start_time'])
        cust = self.customers.get(req.get('customer_id'))
        row = dict.fromkeys(self.cols, 0.0)
        row.update({'hour': start.hour, 'dow': start.dayofweek, 'month': start.month,
                    'is_weekend': int(start.dayofweek >= 5)})
        if cust:
            days = (start - cust['last_session']).total_seconds() / 86400
            row.update({'prev_sessions': cust['prev_sessions'], 'prev_mean_energy': cust['prev_mean_energy'],
                        'prev_mean_duration': cust['prev_mean_duration'], 'days_since_last': max(days, 0.0),
                        'is_first_session': 0})
        else:
            row.update({'prev_sessions': 0, 'prev_mean_energy': self.defaults['prev_mean_energy'],
                        'prev_mean_duration': self.defaults['prev_mean_duration'],
                        'days_since_last': self.defaults['days_since_last'], 'is_first_session': 1})
        for key, val in [('charger_type', ch['charger_type']), ('user_type', req.get('user_type')),
                         ('payment_method', req.get('payment_method')), ('region', ch['region'])]:
            col = '%s_%s' % (key, val)
            if col in row: row[col] = 1.0
        return pd.DataFrame([row])[self.cols], ch, start, cust is not None

    def predict(self, req):
        t0 = time.perf_counter()
        X, ch, start, known = self._row(req)
        dur = float(self.m_dur.predict(X)[0]); en = float(self.m_en.predict(X)[0])
        d_iv = self.iv[('duration', ch['charger_type'])]; e_iv = self.iv[('energy', ch['charger_type'])]
        out = {'model_version': self.VERSION, 'charger_id': req['charger_id'], 'charger_type': ch['charger_type'],
               'station_id': ch['station_id'], 'customer_known': known,
               'predicted_duration_min': round(dur, 1),
               'duration_range_min': [round(dur + d_iv['p10'], 1), round(dur + d_iv['p90'], 1)],
               'predicted_end_time': (start + pd.Timedelta(minutes=dur)).strftime('%Y-%m-%d %H:%M'),
               'predicted_energy_kwh': round(en, 1),
               'energy_range_kwh': [round(en + e_iv['p10'], 1), round(en + e_iv['p90'], 1)]}
        if req.get('price_per_kwh') is not None:
            out['estimated_cost'] = round(en * float(req['price_per_kwh']), 2)
        out['latency_ms'] = round((time.perf_counter() - t0) * 1000, 2)
        return out
