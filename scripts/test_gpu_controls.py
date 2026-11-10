"""Check launch exclusion, RNG replay and absolute-epoch scheduling without training."""
import random,numpy as np,torch
from gpu_runtime import exclusive_job,rng_save,rng_restore
from train_gnn_l1_leaky import learning_rate
with exclusive_job():
 try:
  with exclusive_job():raise AssertionError('Overlapping lock accepted')
 except RuntimeError as e:assert 'lock' in str(e)
 random.seed(42);np.random.seed(42);torch.manual_seed(42);s=rng_save()
 expected=(random.random(),np.random.rand(),torch.rand(3));rng_restore(s)
 assert random.random()==expected[0] and np.random.rand()==expected[1];torch.testing.assert_close(torch.rand(3),expected[2],rtol=0,atol=0)
 assert learning_rate(100)==.001 and learning_rate(101)<.001 and learning_rate(200)==.0001
print('PASS lock exclusion, RNG replay, epoch 100/101/200 schedule')
