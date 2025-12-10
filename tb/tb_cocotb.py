#******************************************************************************
# file:    tb_cocotb_axi_lite.py
#
# author:  JAY CONVERTINO
#
# date:    2025/03/04
#
# about:   Brief
# Cocotb test bench
#
# license: License MIT
# Copyright 2025 Jay Convertino
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to
# deal in the Software without restriction, including without limitation the
# rights to use, copy, modify, merge, publish, distribute, sublicense, and/or
# sell copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
# FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
# IN THE SOFTWARE.
#
#******************************************************************************

import random
import itertools

import cocotb
from cocotb.clock import Clock
from cocotb.utils import get_sim_time
from cocotb.triggers import FallingEdge, RisingEdge, Timer, Event, ReadWrite
from cocotb.binary import BinaryValue

# Function: random_bool
# Return a infinte cycle of random bools
#
# Returns: List
def random_bool():
  temp = []

  for x in range(0, 256):
    temp.append(bool(random.getrandbits(1)))

  return itertools.cycle(temp)

# Function: start_clock
# Start the simulation clock generator.
#
# Parameters:
#   dut - Device under test passed from cocotb test function
def start_clock(dut):
  cocotb.start_soon(Clock(dut.aclk, 2, units="ns").start())
  

# Function: trigger_timeout
# Trigger a timeout once a valid address is asserted
#
# Parameters:
#   dut - Device under test passed from cocotb test function
async def trigger_timeout(dut):
  timeout_counter = 0
  dut.timeout.value = 0
  
  while True:
    await RisingEdge(dut.aclk)
    
    if(dut.connected.value == 1):
      timeout_counter += 1
      
    if(timeout_counter >= 32):
      dut.timeout.value = 1
      
    if(dut.connected.value == 0):
      dut.timeout.value = 0
      timeout_counter = 0
      

# Function: reset_dut
# Cocotb coroutine for resets, used with await to make sure system is reset.
async def reset_dut(dut):
  dut.arstn.value = 0
  await Timer(200, units="ns")
  dut.arstn.value = 1

# Function: increment_test_address
# Coroutine that is identified as a test routine. Assert address up to region max, check for connect and then disconnect.
#
# Parameters:
#   dut - Device under test passed from cocotb.
@cocotb.test()
async def increment_test_write(dut):
    
    start_clock(dut)

    await reset_dut(dut)
    
    await RisingEdge(dut.aclk)

    dut.addr.value = 0
    dut.valid.value = 0
    dut.timeout.value = 0
    
    await RisingEdge(dut.aclk)

    for x in range(0, dut.REGION.value):
      
        cocotb.log.info(f"Testing for succesful write to address {dut.ADDRESS.value + x:#X}")
      
        dut.addr.value = dut.ADDRESS.value + x
        dut.valid.value = 1
        
        await RisingEdge(dut.aclk)
        await ReadWrite()
        
        assert dut.connected.value == 1, "address failed to check and connect"
        
        dut.addr.value = 0
        dut.valid.value = 1
        
        await RisingEdge(dut.aclk)
        await ReadWrite()
        
        assert dut.connected.value == 0, "address failed to check and disconnect"

# Function: increment_test_fail_address
# Coroutine that is identified as a test routine. Assert address up to region max, check for connect and then disconnect.
#
# Parameters:
#   dut - Device under test passed from cocotb.
@cocotb.test()
async def increment_test_fail_address(dut):
    
    start_clock(dut)

    await reset_dut(dut)
    
    await RisingEdge(dut.aclk)

    dut.addr.value = 0
    dut.valid.value = 0
    dut.timeout.value = 0
    
    await RisingEdge(dut.aclk)

    for x in range(dut.REGION.value+1, (dut.REGION.value+1)*2):
      
        dut.addr.value = dut.ADDRESS.value + x
        dut.valid.value = 1
        
        await RisingEdge(dut.aclk)
        await ReadWrite()
        
        assert dut.connected.value == 0, "address failed to check and NOT connect"
        cocotb.log.info(f"Did not connect for invalid address {dut.ADDRESS.value + x:#X}")
  
# Function: increment_test_connect_till_timout
# Coroutine that is identified as a test routine. Assert address up to region max, check for connect and then disconnect.
#
# Parameters:
#   dut - Device under test passed from cocotb.
@cocotb.test()
async def increment_test_connect_till_timout(dut):
    
    start_clock(dut)

    await reset_dut(dut)
    
    await RisingEdge(dut.aclk)
    
    cr = cocotb.start_soon(trigger_timeout(dut))

    dut.addr.value = 0
    dut.valid.value = 0
    
    await RisingEdge(dut.aclk)

    for x in range(0, dut.REGION.value):
      
        dut.addr.value = dut.ADDRESS.value + x
        dut.valid.value = 1
        
        while True:
          await RisingEdge(dut.aclk)
          await ReadWrite()
          
          dut.addr.value = 0
          dut.valid.value = 0
          
          if(dut.timeout.value != 0):
            cocotb.log.info(f"Timeout reached for address {dut.ADDRESS.value + x:#X}")
            break
          
          assert dut.connected.value == 1, "address failed to check and connect"
          
        await RisingEdge(dut.aclk)
        await ReadWrite()
        
        assert dut.connected.value == 0, "address failed to check and disconnect on timeout"
          
    cr.kill()

# Function: no_clock
# Coroutine that is identified as a test routine. This routine tests if no ready when clock is lost
# and device is left in reset.
#
# Parameters:
#   dut - Device under test passed from cocotb.
@cocotb.test()
async def no_clock(dut):

    dut.arstn.value = 0

    await Timer(100, units="ns")

    assert dut.connected.value.integer == 0, "connected is 1!"
