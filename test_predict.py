import numpy as np
from terminal_market import predict

def test_models():
    y=100*np.exp(np.linspace(0,.2,100)+.01*np.sin(np.arange(100)))
    for model in ['naive','linear','holt']:
        r=predict(y,7,model)
        assert len(r['forecast'])==7
        assert np.isfinite(r['rmse'])
        assert np.all(np.array(r['lower'])<=r['forecast'])
        assert np.all(np.array(r['upper'])>=r['forecast'])
