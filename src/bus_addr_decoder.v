//******************************************************************************
// file:    bus_addr_decoder.v
//
// author:  JAY CONVERTINO
//
// date:    2025/12/16
//
// about:   Brief
// Decode input address is in the region specified.
//
// license: License MIT
// Copyright 2025 Jay Convertino
//
// Permission is hereby granted, free of charge, to any person obtaining a copy
// of this software and associated documentation files (the "Software"), to
// deal in the Software without restriction, including without limitation the
// rights to use, copy, modify, merge, publish, distribute, sublicense, and/or
// sell copies of the Software, and to permit persons to whom the Software is
// furnished to do so, subject to the following conditions:
//
// The above copyright notice and this permission notice shall be included in
// all copies or substantial portions of the Software.
//
// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
// IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
// FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
// AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
// LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
// FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
// IN THE SOFTWARE.
//
//******************************************************************************

`resetall
`timescale 1 ns/100 ps
`default_nettype none

/*
 * Module: bus_addr_decoder
 *
 * Decode input address is in the region specified.
 *
 * Parameters:
 *
 *   ADDRESS_WIDTH    - Width of the address port in bits.
 *   ADDRESS          - Addresses for slave .
 *   REGION           - Region for the address that is valid for the SLAVE ADDRESS.
 *
 * Ports:
 *  timeout           - Input that will kick the core out of the connected state.
 *  connected         - Output that when Active high indicates a valid address has been applied.
 *  aclk              - Clock input
 *  arstn             - Negative reset
 *  addr              - Address to decode
 *  valid             - Input address is valid.
 *
 */
module bus_addr_decoder #(
    parameter integer              ADDRESS_WIDTH = 32,
    parameter [ADDRESS_WIDTH-1:0]  ADDRESS = 32'h44A20000,
    parameter [ADDRESS_WIDTH-1:0]  REGION  = 32'h0000FFFF
  ) 
  (
    input   wire                            timeout,
    output  wire                            connected,
    input   wire                            aclk,
    input   wire                            arstn,
    input   wire [ADDRESS_WIDTH-1:0]        addr,
    input   wire                            valid
  );
  
  // Group: States
  // Core has 3 states, that includes an error state.
  //
  //  <WAIT_FOR_ADDR> - d1
  //  <CONNECTED>     - d3
  //  <ERROR>         - d0

  // State: WAIT_FOR_ADDR
  // Wait for a valid input address, and if its in the region of the address signal connect is valid.
  localparam WAIT_FOR_ADDR  = 2'd1;
  // State: CONNECTED
  // Continue to check address in connected state. If a invalid address is applied, then go back to WAIT_FOR_ADDR.
  localparam CONNECTED      = 2'd3;
  // State: ERROR
  // Machine in bad state.
  localparam ERROR          = 2'd0;

  // state register
  reg   [1:0]               r_state;
  reg                       r_connect;
  
  assign connected = r_connect;

  // main logic
  always @(posedge aclk)
  begin
    if(arstn == 1'b0)
    begin
      r_state   <= WAIT_FOR_ADDR;
      r_connect <= 1'b0;
    end else begin
      r_state   <= r_state;
      
      //state machine
      case(r_state)
        WAIT_FOR_ADDR:
        begin
          r_connect <= 1'b0;
          
          //check if the address is in are region, is valid and we are not in a timeout.
          if((addr & ~REGION) == ADDRESS && valid && !timeout)
          begin
            r_connect <= 1'b1;
            r_state   <= CONNECTED;
          end
        end
        CONNECTED:
        begin
          r_connect <= 1'b1;
          
          //check if the address region is invalid or we are in a timeout.
          if((((addr & ~REGION) != ADDRESS) && valid) || timeout)
          begin
            //keep the connection in a timeout for an extra clock cycle. This is for reponse stuff... not really needed.
            r_connect <= timeout;
            r_state   <= WAIT_FOR_ADDR;
          end
        end
        default:
        begin
          r_state   <= WAIT_FOR_ADDR;
          r_connect <= 1'b0;
        end
      endcase
    end
  end
  
endmodule

`resetall
